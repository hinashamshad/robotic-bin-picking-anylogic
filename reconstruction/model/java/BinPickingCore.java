import java.io.Serializable;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.PriorityQueue;
import java.util.Random;

/**
 * Simulation kernel for the robotic bin-picking station of
 * Marolt, Bencak, Mambayil &amp; Lerher (2025), IFAC-PapersOnLine 59-10, 1998-2003.
 *
 * Everything between the BEGIN-CORE and END-CORE markers is copied verbatim into the
 * "Additional class code" of the AnyLogic agent Main by tools/build_alp.py, so the logic
 * that runs inside AnyLogic is byte-for-byte the logic that is compiled and tested here.
 * The code uses only the Java standard library (no AnyLogic API) and Java 11 syntax.
 */
public class BinPickingCore {
// BEGIN-CORE
// ======================================================================================
// ENUMERATIONS
// ======================================================================================

/** The three grippers of the paper (Section 3.1). Index order is used in all arrays. */
public static enum GripperType {
    TWO_FINGER("2F", "Robotiq FT-85 two-finger (parallel)"),
    SOFT("SG", "Soft Robotics mGrip P2 soft gripper"),
    VACUUM("VAC", "Robotiq EPick vacuum gripper");
    public final String code; public final String device;
    GripperType(String code, String device) { this.code = code; this.device = device; }
    public static GripperType of(int i) { return values()[i]; }
}

/** Camera detection-time settings (Section 2 and 3.1). */
public static enum DetectionMode {
    FAST, NORMAL, SLOW;
    public static DetectionMode of(int i) { return values()[i]; }
}

/** Tote occupancy levels used in the laboratory work (Section 3.1). */
public static enum OccupancyLevel {
    ONE_THIRD("1/3", 1.0 / 3.0), TWO_THIRDS("2/3", 2.0 / 3.0), FULL("3/3", 1.0);
    public final String label; public final double fraction;
    OccupancyLevel(String label, double fraction) { this.label = label; this.fraction = fraction; }
    public static OccupancyLevel of(int i) { return values()[i]; }
}

/** The two strategies of Section 3.4. */
public static enum SelectionStrategy {
    MIN_DETECTION_TIME("Minimal detection time"),
    MIN_GRIPPER_EXCHANGES("Minimal number of gripper exchanges");
    public final String label;
    SelectionStrategy(String label) { this.label = label; }
    /** 1 = minimal detection time, 2 = minimal gripper exchanges (paper numbering). */
    public static SelectionStrategy fromPaperNumber(int n) { return n == 2 ? MIN_GRIPPER_EXCHANGES : MIN_DETECTION_TIME; }
}

/** How the minimal-exchange strategy chooses when the mounted gripper is incompatible. */
public static enum ExchangeVariant {
    /** Baseline reconstruction: keep a compatible mounted gripper, else take the compatible gripper with the shortest detection time. */
    RETAIN_CURRENT,
    /** Optional extension (not in the paper): if a change is needed, take the compatible gripper that serves the longest run of upcoming requests. */
    RETAIN_CURRENT_LOOKAHEAD
}

/** How a laboratory detection count is converted into a per-scan probability (assumption, see documentation). */
public static enum SuccessModel {
    /** p = mean successful detections / denominator (default denominator = 20 items, the mean tote content assumed). */
    FRACTION_OF_DENOMINATOR,
    /** p = 1 - exp(-count): probability that a scan finds at least one pick point if detections were Poisson. */
    POISSON_AT_LEAST_ONE
}

/** Orders available at time zero (backlog) or released by a Poisson process. */
public static enum OrderArrivalMode { BACKLOG, POISSON }

/** Operational states of the UR5e manipulator (Figure 2, centre column). */
public static enum RobotState {
    IDLE("Idle"),
    WAITING_FOR_SKU_TOTE("Waiting for SKU tote"),
    CHECKING_COMPATIBILITY("Checking item-gripper compatibility"),
    SELECTING_GRIPPER("Selecting gripper"),
    MOVING_TO_TES("Moving to Tool Exchange System"),
    EXCHANGING_GRIPPER("Exchanging gripper"),
    RETURNING_FROM_TES("Returning from TES"),
    DETECTING("Camera item detection"),
    SELECTING_PICK_POINT("Selecting best pick point"),
    PICKING("Picking item"),
    TRANSFERRING("Transferring item"),
    PLACING("Placing item into order tote"),
    RETURNING_TO_IDLE("Returning to idle position"),
    FINISHED("Finished");
    public final String label;
    RobotState(String label) { this.label = label; }
    public boolean isBusy() {
        return this != IDLE && this != WAITING_FOR_SKU_TOTE && this != FINISHED;
    }
}

/** Life-cycle of an SKU tote (Figure 2, left column). */
public static enum ToteState { IN_TRANSIT_TO_STATION, ACCUMULATED, INDEXING_TO_PICK, AT_PICK_POSITION, CLEARING, RETURNING_TO_ASRS, RETURNED }

/** Life-cycle of an order-tote position (Figure 2, right column). */
public static enum SlotState { EMPTY_TOTE_ARRIVING, ACTIVE, COMPLETED_LEAVING, WAITING_FOR_ORDER, CLOSED }

// ======================================================================================
// EXPERIMENTAL PARAMETER DATABASE (centralised; every value is traceable, see docs)
// ======================================================================================

/** Detection statistics per gripper [g] and mode [m]. */
public static class DetectionParams implements Serializable {
    private static final long serialVersionUID = 1L;
    /** Mean detection time (s). Fast/Slow: paper text (Sec. 4.1); Normal: vector-digitised from Figure 4. */
    public double[][] timeMean = new double[3][3];
    /** SD of detection time (s): half-length of Figure 4 error bars (vector-digitised). */
    public double[][] timeSd = new double[3][3];
    /** Mean number of successful detections. Fast/Slow: paper text; Normal: Figure 3 (digitised). */
    public double[][] countMean = new double[3][3];
    /** SD of the number of successful detections: Figure 3 error bars (digitised). */
    public double[][] countSd = new double[3][3];
    /** ASSUMPTION: items in a tote averaged over the 1/3, 2/3, 3/3 occupancy levels (30-item full tote). */
    public double successDenominator = 20.0;
    public SuccessModel successModel = SuccessModel.FRACTION_OF_DENOMINATOR;
    /** ASSUMPTION: multiplier on detection-time mean and SD per occupancy level (mean 1 keeps the pooled paper values). */
    public double[] occupancyTimeFactor = {0.90, 1.00, 1.10};
    /** ASSUMPTION: probability of each occupancy level in the synthetic dataset (uniform). */
    public double[] occupancyProbability = {1.0 / 3, 1.0 / 3, 1.0 / 3};
    /** Lower bound for a sampled detection time (s); values below are re-sampled (physical validity). */
    public double minDetectionTime = 0.1;

    public static DetectionParams paperDefaults() {
        DetectionParams p = new DetectionParams();
        // rows: 2F, SG, VAC ; columns: FAST, NORMAL, SLOW
        p.timeMean = new double[][] {{3.25, 4.05, 6.34}, {2.45, 3.02, 4.59}, {3.72, 4.62, 7.21}};
        p.timeSd = new double[][] {{0.70, 0.84, 1.26}, {0.32, 0.38, 0.48}, {0.56, 0.64, 0.87}};
        p.countMean = new double[][] {{2.6, 3.10, 3.4}, {4.2, 6.14, 8.0}, {12.6, 12.87, 13.1}};
        p.countSd = new double[][] {{2.24, 2.32, 2.37}, {2.22, 2.18, 2.05}, {7.08, 7.42, 7.54}};
        return p;
    }

    public DetectionParams copy() {
        DetectionParams c = new DetectionParams();
        c.timeMean = deep(timeMean); c.timeSd = deep(timeSd);
        c.countMean = deep(countMean); c.countSd = deep(countSd);
        c.successDenominator = successDenominator; c.successModel = successModel;
        c.occupancyTimeFactor = occupancyTimeFactor.clone();
        c.occupancyProbability = occupancyProbability.clone();
        c.minDetectionTime = minDetectionTime;
        return c;
    }

    private static double[][] deep(double[][] a) {
        double[][] r = new double[a.length][];
        for (int i = 0; i < a.length; i++) r[i] = a[i].clone();
        return r;
    }

    /** Mean per-scan success probability for gripper g, mode m (always within [0,1]). */
    public double successMean(int g, int m) { return toProbability(countMean[g][m]); }
    /** SD of the per-scan success probability (delta method; only used by the FRACTION model). */
    public double successSd(int g, int m) {
        if (successModel == SuccessModel.FRACTION_OF_DENOMINATOR) return countSd[g][m] / successDenominator;
        return Math.exp(-countMean[g][m]) * countSd[g][m];
    }
    public double toProbability(double count) {
        double p = successModel == SuccessModel.FRACTION_OF_DENOMINATOR ? count / successDenominator : 1.0 - Math.exp(-count);
        return clamp01(p);
    }
}

/** All model inputs. Defaults: paper values where reported, documented assumptions otherwise. */
public static class SimConfig implements Serializable {
    private static final long serialVersionUID = 1L;
    // ---- reported in Section 4.2 ----
    public double gripperExchangeTime = 10.0;  // s, total incl. move to TES and back
    public double pickTransferTime = 8.0;      // s, grasp + transfer + place
    public double returnToIdleTime = 2.5;      // s, post-processing / return to idle
    public int numVirtualItems = 500;
    // ---- strategy ----
    public SelectionStrategy strategy = SelectionStrategy.MIN_DETECTION_TIME;
    public ExchangeVariant exchangeVariant = ExchangeVariant.RETAIN_CURRENT;
    public int lookaheadHorizon = 5;
    /** -1 = AUTO (strategy choice for the first item, not counted as an exchange); 0..2 = fixed gripper. */
    public int initialGripper = -1;
    // ---- synthetic data (Section 3.2) ----
    public long seed = 1;
    /** Share of items compatible with 1, 2 and 3 grippers (paper: uniform). */
    public double[] compatibilityShare = {1.0 / 3, 1.0 / 3, 1.0 / 3};
    public DetectionParams detection = DetectionParams.paperDefaults();
    public boolean resampleDetectionTimeAtRuntime = false;
    // ---- ASSUMPTIONS: phase split of reported totals (animation and state statistics only) ----
    public double exchangeMoveToFraction = 0.25, exchangeSwapFraction = 0.50;      // rest = return
    public double pickGraspFraction = 0.25, pickTransferFraction = 0.50;           // rest = place
    public double selectPickPointTime = 0.0;   // not reported -> 0
    public double checkCompatibilityTime = 0.0;
    // ---- ASSUMPTIONS: SKU conveyor loop ----
    public double skuConveyorSpeed = 0.5;      // m/s
    public double inboundLength = 6.0;         // m, AS/RS output -> picking position
    public double returnLength = 6.0;          // m, picking position -> AS/RS input
    public double totePitch = 0.8;             // m, accumulation pitch (tote length + gap)
    public int maxTotesInbound = 3;            // SKU totes allowed between AS/RS and robot (Figure 1 shows 3)
    public boolean releaseToteAfterGrasp = true; // tote may leave once the item is lifted out
    // ---- ASSUMPTIONS: order tote conveyor ----
    public int numOrderSlots = 3;              // paper: three order tote positions
    public double orderConveyorSpeed = 0.5;    // m/s
    public double orderEntryDistance = 1.0;    // m, entry -> position 1
    public double orderSlotPitch = 0.8;        // m, position k -> k+1
    public double orderExitTime = 3.0;         // s, completed tote leaves its position
    // ---- ASSUMPTIONS: orders ----
    public int numOrders = 1000;
    public int orderSizeMin = 1, orderSizeMax = 5;
    public OrderArrivalMode orderArrivalMode = OrderArrivalMode.BACKLOG;
    public double orderArrivalRatePerHour = 120.0;
    /** Optional: if &gt;0, order lines draw SKUs from only the first N items (SKU-concentration sensitivity). */
    public int skuPopulation = 0;
    // ---- EXTENSION: runtime detection failure / retry (off in the baseline) ----
    public boolean detectionRetryEnabled = false;
    public int maxDetectionRetries = 2;
    public double failurePenaltyTime = 5.0;    // s, re-presentation after all retries fail
    // ---- run control ----
    public double maxSimTime = 1.0e7;          // s, safety limit

    public SimConfig copy() {
        SimConfig c = new SimConfig();
        c.gripperExchangeTime = gripperExchangeTime; c.pickTransferTime = pickTransferTime; c.returnToIdleTime = returnToIdleTime;
        c.numVirtualItems = numVirtualItems; c.strategy = strategy; c.exchangeVariant = exchangeVariant; c.lookaheadHorizon = lookaheadHorizon;
        c.initialGripper = initialGripper; c.seed = seed; c.compatibilityShare = compatibilityShare.clone();
        c.detection = detection.copy(); c.resampleDetectionTimeAtRuntime = resampleDetectionTimeAtRuntime;
        c.exchangeMoveToFraction = exchangeMoveToFraction; c.exchangeSwapFraction = exchangeSwapFraction;
        c.pickGraspFraction = pickGraspFraction; c.pickTransferFraction = pickTransferFraction;
        c.selectPickPointTime = selectPickPointTime; c.checkCompatibilityTime = checkCompatibilityTime;
        c.skuConveyorSpeed = skuConveyorSpeed; c.inboundLength = inboundLength; c.returnLength = returnLength; c.totePitch = totePitch;
        c.maxTotesInbound = maxTotesInbound; c.releaseToteAfterGrasp = releaseToteAfterGrasp;
        c.numOrderSlots = numOrderSlots; c.orderConveyorSpeed = orderConveyorSpeed; c.orderEntryDistance = orderEntryDistance;
        c.orderSlotPitch = orderSlotPitch; c.orderExitTime = orderExitTime;
        c.numOrders = numOrders; c.orderSizeMin = orderSizeMin; c.orderSizeMax = orderSizeMax;
        c.orderArrivalMode = orderArrivalMode; c.orderArrivalRatePerHour = orderArrivalRatePerHour; c.skuPopulation = skuPopulation;
        c.detectionRetryEnabled = detectionRetryEnabled; c.maxDetectionRetries = maxDetectionRetries; c.failurePenaltyTime = failurePenaltyTime;
        c.maxSimTime = maxSimTime;
        return c;
    }

    /** Throws IllegalArgumentException on an invalid configuration. */
    public void validate() {
        req(gripperExchangeTime >= 0 && pickTransferTime >= 0 && returnToIdleTime >= 0, "durations must be >= 0");
        req(numVirtualItems >= 1, "numVirtualItems >= 1");
        req(skuConveyorSpeed > 0 && orderConveyorSpeed > 0, "conveyor speeds must be > 0");
        req(inboundLength >= totePitch && totePitch > 0 && returnLength >= 0, "inboundLength >= totePitch > 0");
        req(maxTotesInbound >= 1, "maxTotesInbound >= 1");
        req(numOrderSlots >= 1, "numOrderSlots >= 1");
        req(numOrders >= 1 && orderSizeMin >= 1 && orderSizeMax >= orderSizeMin, "order settings");
        req(orderSizeMax <= numVirtualItems, "orderSizeMax <= numVirtualItems");
        req(initialGripper >= -1 && initialGripper <= 2, "initialGripper in -1..2");
        req(exchangeMoveToFraction >= 0 && exchangeSwapFraction >= 0 && exchangeMoveToFraction + exchangeSwapFraction <= 1, "exchange fractions");
        req(pickGraspFraction >= 0 && pickTransferFraction >= 0 && pickGraspFraction + pickTransferFraction <= 1, "pick fractions");
        req(compatibilityShare.length == 3, "compatibilityShare needs 3 entries");
        double s = 0; for (double v : compatibilityShare) { req(v >= 0, "compatibilityShare >= 0"); s += v; }
        req(s > 0, "compatibilityShare sum > 0");
        req(detection.successDenominator > 0, "successDenominator > 0");
        req(orderArrivalRatePerHour > 0, "orderArrivalRatePerHour > 0");
        for (int g = 0; g < 3; g++) for (int m = 0; m < 3; m++)
            req(detection.timeMean[g][m] > 0 && detection.timeSd[g][m] >= 0, "detection time parameters");
    }
    private static void req(boolean ok, String msg) { if (!ok) throw new IllegalArgumentException("Invalid configuration: " + msg); }
}

// ======================================================================================
// DATA OBJECTS
// ======================================================================================

/** One of the 500 virtual item definitions (Section 3.2). */
public static class SKUItem implements Serializable {
    private static final long serialVersionUID = 1L;
    public int itemId;           // 1..N
    public String skuId;         // "SKU-0001"
    public boolean[] compatible = new boolean[3];
    public int numCompatible;
    public int occupancy;        // OccupancyLevel index
    /** Sampled per-scan success rate for every compatible gripper and every mode (NaN if incompatible). */
    public double[][] sampledSuccess = new double[3][3];
    /** Assigned detection mode per gripper (-1 if incompatible). */
    public int[] mode = {-1, -1, -1};
    /** Assigned detection time per gripper in seconds (NaN if incompatible). */
    public double[] detectionTime = {Double.NaN, Double.NaN, Double.NaN};
    /** Success probability of the assigned mode (used only by the optional retry extension). */
    public double[] assignedSuccess = {Double.NaN, Double.NaN, Double.NaN};

    public String compatibleCodes() {
        StringBuilder b = new StringBuilder();
        for (int g = 0; g < 3; g++) if (compatible[g]) { if (b.length() > 0) b.append('|'); b.append(GripperType.of(g).code); }
        return b.toString();
    }
    /** Compatible gripper with the minimal assigned detection time (ties -> lower index). */
    public int fastestCompatibleGripper() {
        int best = -1;
        for (int g = 0; g < 3; g++) if (compatible[g] && (best < 0 || detectionTime[g] < detectionTime[best])) best = g;
        return best;
    }
}

/** Synthetic dataset generator reproducing Section 3.2 (documented sampling method). */
public static class DatasetGenerator {
    /** Gripper combinations per compatibility category. */
    public static final int[][][] COMBINATIONS = {
        {{0}, {1}, {2}},
        {{0, 1}, {0, 2}, {1, 2}},
        {{0, 1, 2}}
    };

    /**
     * Generates n items with a java.util.Random seeded with seed. The draw order is fixed
     * (category quotas shuffle, then per item: combination, occupancy, per compatible gripper
     * in index order: 3 success-rate draws, mode cascade draws, time draw) so that
     * scripts/generate_dataset.py reproduces the same dataset.
     */
    public static SKUItem[] generate(int n, long seed, double[] share, DetectionParams dp) {
        Random r = new Random(seed);
        int[] quota = quotas(n, share);
        int[] category = new int[n];
        int k = 0;
        for (int c = 0; c < 3; c++) for (int j = 0; j < quota[c]; j++) category[k++] = c;
        for (int i = n - 1; i > 0; i--) { // Fisher-Yates shuffle
            int j = r.nextInt(i + 1);
            int t = category[i]; category[i] = category[j]; category[j] = t;
        }
        SKUItem[] items = new SKUItem[n];
        for (int i = 0; i < n; i++) {
            SKUItem it = new SKUItem();
            it.itemId = i + 1;
            it.skuId = String.format(Locale.ROOT, "SKU-%04d", i + 1);
            int[][] combos = COMBINATIONS[category[i]];
            int[] chosen = combos[r.nextInt(combos.length)];
            for (int g : chosen) it.compatible[g] = true;
            it.numCompatible = chosen.length;
            it.occupancy = sampleIndex(r.nextDouble(), dp.occupancyProbability);
            for (double[] row : it.sampledSuccess) Arrays.fill(row, Double.NaN);
            for (int g = 0; g < 3; g++) {
                if (!it.compatible[g]) continue;
                for (int m = 0; m < 3; m++)
                    it.sampledSuccess[g][m] = clamp01(dp.successMean(g, m) + dp.successSd(g, m) * r.nextGaussian());
                int mode = 2;
                for (int m = 0; m < 2; m++) {
                    if (r.nextDouble() < it.sampledSuccess[g][m]) { mode = m; break; }
                }
                it.mode[g] = mode;
                it.assignedSuccess[g] = it.sampledSuccess[g][mode];
                it.detectionTime[g] = sampleDetectionTime(r, dp, g, mode, it.occupancy);
            }
            items[i] = it;
        }
        return items;
    }

    public static double sampleDetectionTime(Random r, DetectionParams dp, int g, int m, int occ) {
        double f = dp.occupancyTimeFactor[occ];
        double mu = dp.timeMean[g][m] * f, sd = dp.timeSd[g][m] * f;
        for (int tries = 0; tries < 1000; tries++) {
            double t = mu + sd * r.nextGaussian();
            if (t >= dp.minDetectionTime) return t;
        }
        return Math.max(dp.minDetectionTime, mu);
    }

    /** Largest-remainder allocation of n items to the three compatibility categories. */
    public static int[] quotas(int n, double[] share) {
        double s = share[0] + share[1] + share[2];
        int[] q = new int[3]; double[] rem = new double[3]; int used = 0;
        for (int c = 0; c < 3; c++) { double e = n * share[c] / s; q[c] = (int) Math.floor(e); rem[c] = e - q[c]; used += q[c]; }
        while (used < n) {
            int best = 0;
            for (int c = 1; c < 3; c++) if (rem[c] > rem[best] + 1e-12) best = c;
            q[best]++; rem[best] = -1; used++;
        }
        return q;
    }

    static int sampleIndex(double u, double[] p) {
        double s = 0; for (double v : p) s += v;
        double acc = 0;
        for (int i = 0; i < p.length; i++) { acc += p[i] / s; if (u < acc) return i; }
        return p.length - 1;
    }

    public static String csvHeader() {
        StringBuilder b = new StringBuilder("item_id,sku_id,n_compatible,compatible_grippers,occupancy_level");
        for (GripperType g : GripperType.values()) {
            String c = g.code;
            b.append(",compat_").append(c).append(",mode_").append(c).append(",detection_time_s_").append(c)
             .append(",success_fast_").append(c).append(",success_normal_").append(c).append(",success_slow_").append(c)
             .append(",assigned_success_").append(c);
        }
        b.append(",fastest_gripper");
        return b.toString();
    }

    public static String csvRow(SKUItem it) {
        StringBuilder b = new StringBuilder();
        b.append(it.itemId).append(',').append(it.skuId).append(',').append(it.numCompatible).append(',')
         .append(it.compatibleCodes()).append(',').append(OccupancyLevel.of(it.occupancy).label);
        for (int g = 0; g < 3; g++) {
            boolean c = it.compatible[g];
            b.append(',').append(c ? 1 : 0)
             .append(',').append(c ? DetectionMode.of(it.mode[g]).name() : "")
             .append(',').append(c ? f4(it.detectionTime[g]) : "");
            for (int m = 0; m < 3; m++) b.append(',').append(c ? f4(it.sampledSuccess[g][m]) : "");
            b.append(',').append(c ? f4(it.assignedSuccess[g]) : "");
        }
        b.append(',').append(GripperType.of(it.fastestCompatibleGripper()).code);
        return b.toString();
    }

    /** Parses a CSV produced by csvRow (used to load data/synthetic_items_500.csv into AnyLogic). */
    public static SKUItem[] parseCsv(List<String> lines) {
        ArrayList<SKUItem> out = new ArrayList<SKUItem>();
        for (int li = 1; li < lines.size(); li++) {
            String line = lines.get(li).trim();
            if (line.isEmpty()) continue;
            String[] f = line.split(",", -1);
            SKUItem it = new SKUItem();
            it.itemId = Integer.parseInt(f[0]); it.skuId = f[1]; it.numCompatible = Integer.parseInt(f[2]);
            String occ = f[4];
            it.occupancy = occ.equals("1/3") ? 0 : (occ.equals("2/3") ? 1 : 2);
            for (double[] row : it.sampledSuccess) Arrays.fill(row, Double.NaN);
            for (int g = 0; g < 3; g++) {
                int o = 5 + g * 7;
                it.compatible[g] = f[o].equals("1");
                if (!it.compatible[g]) continue;
                it.mode[g] = DetectionMode.valueOf(f[o + 1]).ordinal();
                it.detectionTime[g] = Double.parseDouble(f[o + 2]);
                for (int m = 0; m < 3; m++) it.sampledSuccess[g][m] = Double.parseDouble(f[o + 3 + m]);
                it.assignedSuccess[g] = Double.parseDouble(f[o + 6]);
            }
            out.add(it);
        }
        return out.toArray(new SKUItem[0]);
    }
}

/** A customer order. */
public static class CustomerOrder implements Serializable {
    private static final long serialVersionUID = 1L;
    public int orderId;
    public double releaseTime;
    public int[] itemIndex;     // 0-based indices into the item array
    public int picked;
    public int slot = -1;
    public double startTime = Double.NaN, completionTime = Double.NaN;
    public boolean isComplete() { return picked >= itemIndex.length; }
}

/** One item requirement of one order (the unit of robot work). */
public static class OrderLine implements Serializable {
    private static final long serialVersionUID = 1L;
    public CustomerOrder order;
    public int itemIndex;
    public int sequenceNo;      // position in the SKU sequence
    public double enqueuedTime;
}

/** Generates the order stream (identical for both strategies given the same seed). */
public static class OrderManager {
    public static List<CustomerOrder> generateOrders(SimConfig cfg, int numItems) {
        Random r = new Random(cfg.seed * 1_000_003L + 17L);
        int pop = cfg.skuPopulation > 0 ? Math.min(cfg.skuPopulation, numItems) : numItems;
        ArrayList<CustomerOrder> list = new ArrayList<CustomerOrder>();
        double t = 0;
        for (int i = 0; i < cfg.numOrders; i++) {
            CustomerOrder o = new CustomerOrder();
            o.orderId = i + 1;
            if (cfg.orderArrivalMode == OrderArrivalMode.POISSON) {
                t += -Math.log(1.0 - r.nextDouble()) * 3600.0 / cfg.orderArrivalRatePerHour;
                o.releaseTime = t;
            }
            int size = cfg.orderSizeMin + r.nextInt(cfg.orderSizeMax - cfg.orderSizeMin + 1);
            size = Math.min(size, pop);
            int[] idx = new int[size];
            for (int k = 0; k < size; k++) {   // distinct SKUs within an order
                int cand; boolean dup;
                do {
                    cand = r.nextInt(pop); dup = false;
                    for (int q = 0; q < k; q++) if (idx[q] == cand) { dup = true; break; }
                } while (dup);
                idx[k] = cand;
            }
            o.itemIndex = idx;
            list.add(o);
        }
        return list;
    }
}

/** An SKU tote travelling AS/RS -> picking position -> AS/RS. */
public static class SKUTote implements Serializable {
    private static final long serialVersionUID = 1L;
    public int toteId;
    public int itemIndex;
    public ArrayDeque<OrderLine> lines = new ArrayDeque<OrderLine>();
    public int linesTotal;
    public ToteState state = ToteState.IN_TRANSIT_TO_STATION;
    public double dispatchTime, arrivalAtPickTime = Double.NaN, releaseTime = Double.NaN, returnTime = Double.NaN;
    // animation: movement segment along the loop, in metres from the AS/RS output point
    public double segStartTime, segEndTime, segFrom, segTo;
    public double positionAt(double t) {
        if (segEndTime <= segStartTime || t >= segEndTime) return segTo;
        if (t <= segStartTime) return segFrom;
        return segFrom + (segTo - segFrom) * (t - segStartTime) / (segEndTime - segStartTime);
    }
}

/** One order-tote position on the order conveyor. */
public static class OrderTote implements Serializable {
    private static final long serialVersionUID = 1L;
    public int slotIndex;
    public SlotState state = SlotState.WAITING_FOR_ORDER;
    public CustomerOrder order;
    public double stateStart, stateEnd;
    public int totesUsed;
}

/** Tool Exchange System: mounted-gripper bookkeeping and exchange statistics. */
public static class ToolExchangeSystem implements Serializable {
    private static final long serialVersionUID = 1L;
    public int mounted = -1;
    public int exchanges;
    public double exchangeTimeTotal;
    public int[] exchangesTo = new int[3];
    public double[] mountedTime = new double[3];
    public double lastMountChange;
    public void mount(int g, double now, boolean countAsExchange, double duration) {
        if (mounted >= 0) mountedTime[mounted] += now - lastMountChange;
        lastMountChange = now;
        if (countAsExchange && mounted != g) { exchanges++; exchangeTimeTotal += duration; exchangesTo[g]++; }
        mounted = g;
    }
    public void close(double now) { if (mounted >= 0) { mountedTime[mounted] += now - lastMountChange; lastMountChange = now; } }
}

/** Machine-vision system (Pickit M-HD2 abstraction): detection time and success. */
public static class VisionSystem implements Serializable {
    private static final long serialVersionUID = 1L;
    public int detections, failures, retries, penalties;
    public double detectionTimeTotal;
    public double[] detectionTimeByGripper = new double[3];
    public int[] detectionsByGripper = new int[3];
    public int[] detectionsByMode = new int[3];
    public int lastMode = -1;

    /** Detection duration for item it with gripper g (dataset value unless runtime re-sampling is enabled). */
    public double calculateDetectionTime(SKUItem it, int g, SimConfig cfg, Random rng) {
        if (cfg.resampleDetectionTimeAtRuntime)
            return DatasetGenerator.sampleDetectionTime(rng, cfg.detection, g, it.mode[g], it.occupancy);
        return it.detectionTime[g];
    }
    /** Extension only: Bernoulli draw with the assigned-mode success probability. */
    public boolean evaluateDetectionSuccess(SKUItem it, int g, Random rng) {
        return rng.nextDouble() < clamp01(it.assignedSuccess[g]);
    }
}

/** One completed pick (for export and conservation checks). */
public static class PickRecord implements Serializable {
    private static final long serialVersionUID = 1L;
    public int seq, orderId, itemId, gripper, mode, slot, attempts;
    public boolean exchanged;
    public double cycleStart, exchangeTime, waitTote, detectionTime, pickDone, cycleEnd;
}

/** Aggregated statistics of one run. */
public static class StatisticsManager implements Serializable {
    private static final long serialVersionUID = 1L;
    public double[] stateTime = new double[RobotState.values().length];
    public ArrayList<PickRecord> picks = new ArrayList<PickRecord>();
    public ArrayList<double[]> orderCompletions = new ArrayList<double[]>(); // {time, orderId, flowTime}
    public int itemsPicked, ordersCompleted, totesDispatched, totesReturned;
    public double toteWaitTime;      // robot waiting for an SKU tote at the picking position
    public double robotCycleTimeSum; // sum of per-item robot cycles
    public int robotCycles;          // completed robot cycles (pick placed and robot back at idle)
    public double lastPickTime, lastOrderTime;
    public int[] picksByGripper = new int[3];
    public double orderFlowTimeSum;
    public void reset() {
        Arrays.fill(stateTime, 0); picks.clear(); orderCompletions.clear();
        itemsPicked = ordersCompleted = totesDispatched = totesReturned = 0;
        toteWaitTime = robotCycleTimeSum = lastPickTime = lastOrderTime = orderFlowTimeSum = 0;
        robotCycles = 0;
        Arrays.fill(picksByGripper, 0);
    }
}

/** Results of one run, computed only from simulation events. */
public static class RunResult implements Serializable {
    private static final long serialVersionUID = 1L;
    public String strategy; public long seed; public boolean completed;
    public double makespan;               // s, time the last order was completed
    public int itemsPicked, ordersCompleted, gripperExchanges;
    public double avgItemCycleTime;       // s, makespan / items picked (mean time between picks)
    public double avgRobotCycleTime;      // s, mean per-item robot cycle (exchange+wait+detect+pick+return)
    public double avgDetectionTime;       // s, mean detection duration per pick (incl. retries)
    public double itemsPerHour, ordersPerHour;
    public double totalExchangeTime, robotUtilization, toteWaitTime, avgOrderFlowTime;
    public double exchangesPerPick;
    public int detectionFailures, detectionRetries;
    public double[] picksShareByGripper = new double[3];
    public double[] detectionsShareByMode = new double[3];

    public static String csvHeader() {
        return "strategy,seed,completed,items_picked,orders_completed,makespan_s,avg_item_cycle_time_s,avg_robot_cycle_time_s,"
             + "orders_per_hour,items_per_hour,gripper_exchanges,exchanges_per_pick,avg_detection_time_s,total_exchange_time_s,"
             + "robot_utilization,tote_wait_time_s,avg_order_flow_time_s,detection_failures,detection_retries,"
             + "share_picks_2F,share_picks_SG,share_picks_VAC,share_mode_fast,share_mode_normal,share_mode_slow";
    }
    public String csvRow() {
        return String.join(",", strategy, Long.toString(seed), Boolean.toString(completed), Integer.toString(itemsPicked),
            Integer.toString(ordersCompleted), f4(makespan), f4(avgItemCycleTime), f4(avgRobotCycleTime), f4(ordersPerHour),
            f4(itemsPerHour), Integer.toString(gripperExchanges), f4(exchangesPerPick), f4(avgDetectionTime), f4(totalExchangeTime),
            f4(robotUtilization), f4(toteWaitTime), f4(avgOrderFlowTime), Integer.toString(detectionFailures), Integer.toString(detectionRetries),
            f4(picksShareByGripper[0]), f4(picksShareByGripper[1]), f4(picksShareByGripper[2]),
            f4(detectionsShareByMode[0]), f4(detectionsShareByMode[1]), f4(detectionsShareByMode[2]));
    }
}

/** Robot arm: state machine bookkeeping (the transitions are driven by PickingEngine). */
public static class RobotArm implements Serializable {
    private static final long serialVersionUID = 1L;
    public RobotState state = RobotState.IDLE;
    public double stateStart, stateEnd;
    public OrderLine line;          // line currently handled
    public SKUTote tote;            // tote the current line is picked from
    public int selectedGripper = -1;
    public int attempts;
    public PickRecord rec;
    public RobotState previousState = RobotState.IDLE;
}

/** Future-event-list entry of the kernel. */
public static class SimEvent implements Comparable<SimEvent>, Serializable {
    private static final long serialVersionUID = 1L;
    public static final int TOTE_AT_PREPICK = 1, TOTE_AT_PICK = 2, TOTE_CLEARED = 3, TOTE_RETURNED = 4,
        ROBOT_PHASE_END = 5, SLOT_TOTE_ARRIVED = 6, SLOT_TOTE_LEFT = 7, ORDER_RELEASED = 8;
    public double time; public long seq; public int type; public Object ref; public int index;
    public int compareTo(SimEvent o) {
        int c = Double.compare(time, o.time);
        return c != 0 ? c : Long.compare(seq, o.seq);
    }
}

// ======================================================================================
// THE PICKING STATION ENGINE
// ======================================================================================

/**
 * Next-event simulation of the order-picking station. Time is in seconds relative to the
 * engine's own zero. Inside AnyLogic, an event of the agent Main fires at every
 * nextEventTime() and calls processEventsUntil(time()); standalone, runToEnd() loops.
 */
public static class PickingEngine implements Serializable {
    private static final long serialVersionUID = 1L;
    public final SimConfig cfg;
    public final SKUItem[] items;
    public final List<CustomerOrder> orders;
    public double now = 0;
    public boolean finished = false;
    private final PriorityQueue<SimEvent> fel = new PriorityQueue<SimEvent>();
    private long seq = 0;
    private final Random runtimeRng;
    private int nextOrder = 0;
    private int lineSeq = 0, toteSeq = 0;
    public final ArrayDeque<OrderLine> pendingLines = new ArrayDeque<OrderLine>();
    public final ArrayList<SKUTote> inbound = new ArrayList<SKUTote>();   // dispatched, not yet cleared from pick
    public final ArrayList<SKUTote> returning = new ArrayList<SKUTote>();
    public SKUTote atPick = null;
    private boolean pickPositionReserved = false;
    public final OrderTote[] slots;
    public final RobotArm robot = new RobotArm();
    public final ToolExchangeSystem tes = new ToolExchangeSystem();
    public final VisionSystem vision = new VisionSystem();
    public final StatisticsManager stats = new StatisticsManager();
    private final ArrayDeque<CustomerOrder> releasedOrders = new ArrayDeque<CustomerOrder>();
    /** Optional listener (AnyLogic uses it to log transitions); may be null. */
    public transient EngineListener listener;

    public PickingEngine(SimConfig cfg, SKUItem[] items) {
        cfg.validate();
        this.cfg = cfg;
        this.items = items;
        this.orders = OrderManager.generateOrders(cfg, items.length);
        this.runtimeRng = new Random(cfg.seed * 7_919L + 3L);
        this.slots = new OrderTote[cfg.numOrderSlots];
        for (int s = 0; s < slots.length; s++) { slots[s] = new OrderTote(); slots[s].slotIndex = s; }
        initialise();
    }

    /** Convenience: generate the synthetic dataset from cfg and build an engine. */
    public static PickingEngine create(SimConfig cfg) {
        SKUItem[] it = DatasetGenerator.generate(cfg.numVirtualItems, cfg.seed, cfg.compatibilityShare, cfg.detection);
        return new PickingEngine(cfg, it);
    }

    private void initialise() {
        stats.reset();
        robot.state = RobotState.IDLE; robot.stateStart = 0; robot.stateEnd = 0;
        if (cfg.orderArrivalMode == OrderArrivalMode.BACKLOG) {
            for (CustomerOrder o : orders) releasedOrders.add(o);
            nextOrder = orders.size();
        } else if (!orders.isEmpty()) {
            schedule(orders.get(0).releaseTime, SimEvent.ORDER_RELEASED, null, 0);
        }
        for (int s = 0; s < slots.length; s++) startEmptyToteInfeed(slots[s], 0.0);
        if (cfg.initialGripper >= 0) tes.mount(cfg.initialGripper, 0, false, 0);
    }

    // ---------------- event list ----------------
    private void schedule(double t, int type, Object ref, int index) {
        SimEvent e = new SimEvent();
        e.time = t; e.seq = seq++; e.type = type; e.ref = ref; e.index = index;
        fel.add(e);
    }
    public double nextEventTime() { return fel.isEmpty() || finished ? Double.POSITIVE_INFINITY : fel.peek().time; }

    /** Processes all events with time <= t. Returns the number of events handled. */
    public int processEventsUntil(double t) {
        int n = 0;
        while (!finished && !fel.isEmpty() && fel.peek().time <= t + 1e-9) {
            SimEvent e = fel.poll();
            if (e.time > cfg.maxSimTime) { finish(cfg.maxSimTime); break; }
            now = Math.max(now, e.time);
            handle(e);
            n++;
            if (n > 10_000_000) throw new IllegalStateException("Event storm: possible infinite loop");
        }
        if (!finished && fel.isEmpty()) finish(now);   // nothing left to do (deadlock guard)
        return n;
    }

    /** Runs the whole experiment without animation and returns the results. */
    public RunResult runToEnd() {
        long guard = 0;
        while (!finished) {
            double t = nextEventTime();
            if (Double.isInfinite(t)) { finish(now); break; }
            processEventsUntil(t);
            if (++guard > 50_000_000L) throw new IllegalStateException("Run did not terminate");
        }
        return results();
    }

    private void handle(SimEvent e) {
        switch (e.type) {
            case SimEvent.TOTE_AT_PREPICK: onToteAtPrepick((SKUTote) e.ref); break;
            case SimEvent.TOTE_AT_PICK: onToteAtPick((SKUTote) e.ref); break;
            case SimEvent.TOTE_CLEARED: onToteCleared((SKUTote) e.ref); break;
            case SimEvent.TOTE_RETURNED: onToteReturned((SKUTote) e.ref); break;
            case SimEvent.ROBOT_PHASE_END: onRobotPhaseEnd(); break;
            case SimEvent.SLOT_TOTE_ARRIVED: onSlotToteArrived(slots[e.index]); break;
            case SimEvent.SLOT_TOTE_LEFT: onSlotToteLeft(slots[e.index]); break;
            case SimEvent.ORDER_RELEASED: onOrderReleased(); break;
            default: throw new IllegalStateException("Unknown event " + e.type);
        }
    }

    // ---------------- order totes (Figure 2, right column) ----------------
    private double infeedTime(int slot) {
        return (cfg.orderEntryDistance + slot * cfg.orderSlotPitch) / cfg.orderConveyorSpeed;
    }
    private void startEmptyToteInfeed(OrderTote s, double delayBefore) {
        s.state = SlotState.EMPTY_TOTE_ARRIVING;
        s.order = null;
        s.stateStart = now + delayBefore;
        s.stateEnd = s.stateStart + infeedTime(s.slotIndex);
        s.totesUsed++;
        schedule(s.stateEnd, SimEvent.SLOT_TOTE_ARRIVED, null, s.slotIndex);
    }
    private void onSlotToteArrived(OrderTote s) {
        s.state = SlotState.WAITING_FOR_ORDER; s.stateStart = now; s.stateEnd = now;
        assignOrderToSlot(s);
    }
    private void assignOrderToSlot(OrderTote s) {
        if (s.state != SlotState.WAITING_FOR_ORDER) return;
        CustomerOrder o = releasedOrders.poll();
        if (o == null) {
            if (nextOrder >= orders.size() && allOrdersAssigned()) s.state = SlotState.CLOSED;
            return;
        }
        s.order = o; o.slot = s.slotIndex; o.startTime = now;
        s.state = SlotState.ACTIVE; s.stateStart = now;
        for (int idx : o.itemIndex) {
            OrderLine l = new OrderLine();
            l.order = o; l.itemIndex = idx; l.sequenceNo = ++lineSeq; l.enqueuedTime = now;
            pendingLines.add(l);
        }
        dispatchTotes();
        robotTryStart();
    }
    private boolean allOrdersAssigned() { return releasedOrders.isEmpty(); }
    private void onSlotToteLeft(OrderTote s) {
        boolean more = !releasedOrders.isEmpty() || nextOrder < orders.size();
        if (more) startEmptyToteInfeed(s, 0.0);
        else { s.state = SlotState.CLOSED; s.order = null; }
    }
    private void onOrderReleased() {
        CustomerOrder o = orders.get(nextOrder++);
        releasedOrders.add(o);
        if (nextOrder < orders.size()) schedule(orders.get(nextOrder).releaseTime, SimEvent.ORDER_RELEASED, null, 0);
        for (OrderTote s : slots) if (s.state == SlotState.WAITING_FOR_ORDER || s.state == SlotState.CLOSED) {
            if (s.state == SlotState.CLOSED) s.state = SlotState.WAITING_FOR_ORDER;
            assignOrderToSlot(s);
        }
    }
    private void completeLine(OrderLine l) {
        CustomerOrder o = l.order;
        o.picked++;
        if (o.isComplete()) {
            o.completionTime = now;
            stats.ordersCompleted++;
            stats.lastOrderTime = now;
            stats.orderFlowTimeSum += now - o.startTime;
            stats.orderCompletions.add(new double[] {now, o.orderId, now - o.startTime});
            OrderTote s = slots[o.slot];
            s.state = SlotState.COMPLETED_LEAVING; s.stateStart = now; s.stateEnd = now + cfg.orderExitTime;
            schedule(s.stateEnd, SimEvent.SLOT_TOTE_LEFT, null, s.slotIndex);
            if (stats.ordersCompleted == orders.size()) finish(now);
        }
    }

    // ---------------- SKU totes: AS/RS + conveyor loop (Figure 2, left column) ----------------
    /** AS/RS: the required SKU tote is always available (paper assumption); release onto the inbound conveyor. */
    private void dispatchTotes() {
        while (inbound.size() < cfg.maxTotesInbound && !pendingLines.isEmpty()) {
            OrderLine first = pendingLines.poll();
            SKUTote t = new SKUTote();
            t.toteId = ++toteSeq; t.itemIndex = first.itemIndex; t.lines.add(first);
            // consolidate consecutive requests for the same SKU into one tote visit
            while (!pendingLines.isEmpty() && pendingLines.peek().itemIndex == first.itemIndex) t.lines.add(pendingLines.poll());
            t.linesTotal = t.lines.size();
            t.dispatchTime = now;
            t.state = ToteState.IN_TRANSIT_TO_STATION;
            double prepick = cfg.inboundLength - cfg.totePitch;   // accumulation point in front of the picking position
            t.segStartTime = now; t.segFrom = 0; t.segTo = prepick;
            t.segEndTime = now + prepick / cfg.skuConveyorSpeed;
            inbound.add(t);
            stats.totesDispatched++;
            schedule(t.segEndTime, SimEvent.TOTE_AT_PREPICK, t, 0);
        }
    }
    private void onToteAtPrepick(SKUTote t) {
        t.state = ToteState.ACCUMULATED;
        tryIndexNextTote();
    }
    private void tryIndexNextTote() {
        if (pickPositionReserved) return;
        for (SKUTote t : inbound) {
            if (t.state == ToteState.ACCUMULATED) {
                pickPositionReserved = true;
                t.state = ToteState.INDEXING_TO_PICK;
                t.segStartTime = now; t.segFrom = cfg.inboundLength - cfg.totePitch; t.segTo = cfg.inboundLength;
                t.segEndTime = now + cfg.totePitch / cfg.skuConveyorSpeed;
                schedule(t.segEndTime, SimEvent.TOTE_AT_PICK, t, 0);
                return;
            }
            if (t.state == ToteState.IN_TRANSIT_TO_STATION) return;   // FIFO: earlier tote not there yet
        }
    }
    private void onToteAtPick(SKUTote t) {
        t.state = ToteState.AT_PICK_POSITION;
        t.arrivalAtPickTime = now;
        atPick = t;
        if (robot.state == RobotState.WAITING_FOR_SKU_TOTE && robot.tote == t) {
            stats.toteWaitTime += now - robot.stateStart;
            robot.rec.waitTote = now - robot.stateStart;
            startDetection();
        }
    }
    private void releaseTote(SKUTote t) {
        t.state = ToteState.CLEARING;
        t.releaseTime = now;
        t.segStartTime = now; t.segFrom = cfg.inboundLength; t.segTo = cfg.inboundLength + cfg.totePitch;
        t.segEndTime = now + cfg.totePitch / cfg.skuConveyorSpeed;
        schedule(t.segEndTime, SimEvent.TOTE_CLEARED, t, 0);
    }
    private void onToteCleared(SKUTote t) {
        if (atPick == t) atPick = null;
        inbound.remove(t);
        pickPositionReserved = false;
        t.state = ToteState.RETURNING_TO_ASRS;
        t.segStartTime = now; t.segFrom = cfg.inboundLength + cfg.totePitch; t.segTo = cfg.inboundLength + cfg.returnLength;
        double rest = Math.max(0, cfg.returnLength - cfg.totePitch);
        t.segEndTime = now + rest / cfg.skuConveyorSpeed;
        returning.add(t);
        schedule(t.segEndTime, SimEvent.TOTE_RETURNED, t, 0);
        dispatchTotes();
        tryIndexNextTote();
        robotTryStart();
    }
    private void onToteReturned(SKUTote t) {
        t.state = ToteState.RETURNED; t.returnTime = now;
        returning.remove(t);
        stats.totesReturned++;
    }

    // ---------------- robot (Figure 2, centre column) ----------------
    private void setRobotState(RobotState s, double duration) {
        stats.stateTime[robot.state.ordinal()] += now - robot.stateStart;
        robot.previousState = robot.state;
        robot.state = s; robot.stateStart = now; robot.stateEnd = now + duration;
        if (listener != null) listener.onRobotState(this, s);
    }
    private void phase(RobotState s, double duration) {
        setRobotState(s, Math.max(0.0, duration));
        schedule(robot.stateEnd, SimEvent.ROBOT_PHASE_END, null, 0);
    }

    /** Next line the robot must serve: the first remaining line of the first tote in conveyor order. */
    private OrderLine nextLineForRobot() {
        for (SKUTote t : inbound) if (!t.lines.isEmpty()) { robot.tote = t; return t.lines.peek(); }
        return null;
    }

    private void robotTryStart() {
        if (finished || robot.state != RobotState.IDLE) return;
        OrderLine l = nextLineForRobot();
        if (l == null) return;
        robot.line = l;
        robot.attempts = 0;
        robot.rec = new PickRecord();
        robot.rec.cycleStart = now;
        robot.rec.seq = l.sequenceNo; robot.rec.orderId = l.order.orderId;
        robot.rec.itemId = items[l.itemIndex].itemId; robot.rec.slot = l.order.slot;
        phase(RobotState.CHECKING_COMPATIBILITY, cfg.checkCompatibilityTime);
    }

    private void onRobotPhaseEnd() {
        switch (robot.state) {
            case CHECKING_COMPATIBILITY: {
                setRobotState(RobotState.SELECTING_GRIPPER, 0);
                SKUItem it = items[robot.line.itemIndex];
                int g = selectGripper(it);
                robot.selectedGripper = g;
                robot.rec.gripper = g;
                if (tes.mounted < 0) {                       // AUTO initial gripper: mount without counting
                    tes.mount(g, now, false, 0);
                }
                if (tes.mounted != g) {
                    robot.rec.exchanged = true;
                    robot.rec.exchangeTime = cfg.gripperExchangeTime;
                    phase(RobotState.MOVING_TO_TES, cfg.gripperExchangeTime * cfg.exchangeMoveToFraction);
                } else {
                    goToTote();
                }
                break;
            }
            case MOVING_TO_TES:
                phase(RobotState.EXCHANGING_GRIPPER, cfg.gripperExchangeTime * cfg.exchangeSwapFraction);
                break;
            case EXCHANGING_GRIPPER:
                performGripperExchange(robot.selectedGripper);
                phase(RobotState.RETURNING_FROM_TES, cfg.gripperExchangeTime * (1 - cfg.exchangeMoveToFraction - cfg.exchangeSwapFraction));
                break;
            case RETURNING_FROM_TES:
                goToTote();
                break;
            case DETECTING:
                onDetectionEnd();
                break;
            case SELECTING_PICK_POINT:
                phase(RobotState.PICKING, cfg.pickTransferTime * cfg.pickGraspFraction);
                break;
            case PICKING: {
                SKUTote t = robot.tote;
                t.lines.poll();                               // item has left the tote
                if (t.lines.isEmpty() && cfg.releaseToteAfterGrasp) releaseTote(t);
                phase(RobotState.TRANSFERRING, cfg.pickTransferTime * cfg.pickTransferFraction);
                break;
            }
            case TRANSFERRING:
                phase(RobotState.PLACING, cfg.pickTransferTime * (1 - cfg.pickGraspFraction - cfg.pickTransferFraction));
                break;
            case PLACING:
                processPickingOperation();
                phase(RobotState.RETURNING_TO_IDLE, cfg.returnToIdleTime);
                break;
            case RETURNING_TO_IDLE:
                robot.rec.cycleEnd = now;
                stats.robotCycleTimeSum += now - robot.rec.cycleStart;
                stats.robotCycles++;
                stats.picks.add(robot.rec);
                robot.line = null; robot.rec = null;
                setRobotState(finished ? RobotState.FINISHED : RobotState.IDLE, 0);
                robotTryStart();
                break;
            default:
                throw new IllegalStateException("Unexpected robot phase end in " + robot.state);
        }
    }

    private void goToTote() {
        if (atPick == robot.tote && robot.tote.state == ToteState.AT_PICK_POSITION) {
            robot.rec.waitTote = 0;
            startDetection();
        } else {
            setRobotState(RobotState.WAITING_FOR_SKU_TOTE, 0);
        }
    }

    private void startDetection() {
        SKUItem it = items[robot.line.itemIndex];
        int g = tes.mounted;
        if (!it.compatible[g]) throw new IllegalStateException("Mounted gripper incompatible with item " + it.itemId);
        double d = vision.calculateDetectionTime(it, g, cfg, runtimeRng);
        robot.attempts++;
        vision.detections++;
        vision.detectionTimeTotal += d;
        vision.detectionTimeByGripper[g] += d;
        vision.detectionsByGripper[g]++;
        vision.detectionsByMode[it.mode[g]]++;
        vision.lastMode = it.mode[g];
        robot.rec.detectionTime += d;
        robot.rec.mode = it.mode[g];
        phase(RobotState.DETECTING, d);
    }

    private void onDetectionEnd() {
        SKUItem it = items[robot.line.itemIndex];
        boolean ok = true;
        if (cfg.detectionRetryEnabled) {
            ok = vision.evaluateDetectionSuccess(it, tes.mounted, runtimeRng);
            if (!ok) {
                vision.failures++;
                if (robot.attempts <= cfg.maxDetectionRetries) { vision.retries++; startDetection(); return; }
                vision.penalties++;
                // all retries failed: tote is re-presented (penalty) and the pick then proceeds
                phase(RobotState.SELECTING_PICK_POINT, cfg.selectPickPointTime + cfg.failurePenaltyTime);
                robot.rec.attempts = robot.attempts;
                return;
            }
        }
        robot.rec.attempts = robot.attempts;
        phase(RobotState.SELECTING_PICK_POINT, cfg.selectPickPointTime);
    }

    /** Places the item into its order tote and updates all counters. */
    private void processPickingOperation() {
        OrderLine l = robot.line;
        SKUTote t = robot.tote;
        if (t.lines.isEmpty() && !cfg.releaseToteAfterGrasp && t.state == ToteState.AT_PICK_POSITION) releaseTote(t);
        stats.itemsPicked++;
        stats.picksByGripper[tes.mounted]++;
        stats.lastPickTime = now;
        robot.rec.pickDone = now;
        completeLine(l);
    }

    public void performGripperExchange(int g) {
        tes.mount(g, now, true, cfg.gripperExchangeTime);
    }

    // ---------------- strategies (Section 3.4) ----------------
    public int selectGripper(SKUItem it) {
        if (cfg.strategy == SelectionStrategy.MIN_DETECTION_TIME) return selectMinimumDetectionTimeGripper(it);
        return selectMinimumExchangeGripper(it);
    }
    /** Strategy 1: compatible gripper with the lowest assigned detection time (exchanges ignored). */
    public int selectMinimumDetectionTimeGripper(SKUItem it) { return it.fastestCompatibleGripper(); }
    /** Strategy 2 (baseline reconstruction): keep the mounted gripper whenever it is compatible. */
    public int selectMinimumExchangeGripper(SKUItem it) {
        int m = tes.mounted;
        if (m >= 0 && it.compatible[m]) return m;
        if (cfg.exchangeVariant == ExchangeVariant.RETAIN_CURRENT || m < 0) return it.fastestCompatibleGripper();
        // optional look-ahead: gripper compatible with the longest run of upcoming lines
        List<Integer> upcoming = upcomingItems(cfg.lookaheadHorizon);
        int best = -1, bestRun = -1;
        for (int g = 0; g < 3; g++) {
            if (!it.compatible[g]) continue;
            int run = 0;
            for (int idx : upcoming) { if (items[idx].compatible[g]) run++; else break; }
            if (run > bestRun || (run == bestRun && it.detectionTime[g] < it.detectionTime[best])) { best = g; bestRun = run; }
        }
        return best;
    }
    private List<Integer> upcomingItems(int h) {
        ArrayList<Integer> list = new ArrayList<Integer>();
        boolean skippedCurrent = false;
        for (SKUTote t : inbound) for (OrderLine l : t.lines) {
            if (!skippedCurrent && l == robot.line) { skippedCurrent = true; continue; }
            if (list.size() < h) list.add(l.itemIndex);
        }
        for (OrderLine l : pendingLines) if (list.size() < h) list.add(l.itemIndex);
        return list;
    }

    // ---------------- termination & results ----------------
    private void finish(double t) {
        if (finished) return;
        now = Math.max(now, t);
        finished = true;
        stats.stateTime[robot.state.ordinal()] += now - robot.stateStart;
        robot.stateStart = now;
        tes.close(now);
        // keep the record of the final pick (placed, robot not yet back at idle)
        if (robot.rec != null && robot.rec.pickDone > 0 && !stats.picks.contains(robot.rec)) {
            robot.rec.cycleEnd = Double.NaN;
            stats.picks.add(robot.rec);
        }
    }

    public boolean isComplete() { return stats.ordersCompleted == orders.size(); }

    public RunResult results() {
        RunResult r = new RunResult();
        r.strategy = cfg.strategy.name(); r.seed = cfg.seed; r.completed = isComplete();
        double T = isComplete() ? stats.lastOrderTime : now;
        r.makespan = T;
        r.itemsPicked = stats.itemsPicked; r.ordersCompleted = stats.ordersCompleted;
        r.gripperExchanges = tes.exchanges;
        r.totalExchangeTime = tes.exchangeTimeTotal;
        r.avgItemCycleTime = stats.itemsPicked > 0 ? T / stats.itemsPicked : Double.NaN;
        r.avgRobotCycleTime = stats.robotCycles == 0 ? Double.NaN : stats.robotCycleTimeSum / stats.robotCycles;
        r.avgDetectionTime = stats.itemsPicked > 0 ? vision.detectionTimeTotal / Math.max(1, vision.detections) : Double.NaN;
        r.itemsPerHour = T > 0 ? stats.itemsPicked * 3600.0 / T : 0;
        r.ordersPerHour = T > 0 ? stats.ordersCompleted * 3600.0 / T : 0;
        double busy = 0;
        for (RobotState s : RobotState.values()) if (s.isBusy()) busy += stats.stateTime[s.ordinal()];
        r.robotUtilization = T > 0 ? busy / T : 0;
        r.toteWaitTime = stats.toteWaitTime;
        r.avgOrderFlowTime = stats.ordersCompleted > 0 ? stats.orderFlowTimeSum / stats.ordersCompleted : Double.NaN;
        r.exchangesPerPick = stats.itemsPicked > 0 ? (double) tes.exchanges / stats.itemsPicked : 0;
        r.detectionFailures = vision.failures; r.detectionRetries = vision.retries;
        for (int g = 0; g < 3; g++) r.picksShareByGripper[g] = stats.itemsPicked > 0 ? (double) stats.picksByGripper[g] / stats.itemsPicked : 0;
        for (int m = 0; m < 3; m++) r.detectionsShareByMode[m] = vision.detections > 0 ? (double) vision.detectionsByMode[m] / vision.detections : 0;
        return r;
    }

    // ---------------- live indicators (dashboard) ----------------
    public double robotBusyTime() {
        double busy = 0;
        for (RobotState s : RobotState.values()) if (s.isBusy()) busy += stats.stateTime[s.ordinal()];
        if (robot.state.isBusy()) busy += now - robot.stateStart;
        return busy;
    }
    public double stateTimeIncludingCurrent(RobotState s) {
        double v = stats.stateTime[s.ordinal()];
        if (robot.state == s && !finished) v += now - robot.stateStart;
        return v;
    }
    public int workInProgressOrders() {
        int n = 0; for (OrderTote s : slots) if (s.state == SlotState.ACTIVE) n++; return n;
    }
    public int totesInSystem() { return inbound.size() + returning.size(); }
    public int pendingRequests() {
        int n = pendingLines.size(); for (SKUTote t : inbound) n += t.lines.size(); return n;
    }
    public double robotPhaseProgress(double t) {
        if (robot.stateEnd <= robot.stateStart) return 1.0;
        return Math.max(0, Math.min(1, (t - robot.stateStart) / (robot.stateEnd - robot.stateStart)));
    }

    /** Conservation check: dispatched lines = picked + still in totes; every picked item belongs to a completed or active order. */
    public String verifyConservation() {
        int linesTotal = 0; for (CustomerOrder o : orders) if (o.slot >= 0) linesTotal += o.itemIndex.length;
        int inTotes = 0; for (SKUTote t : inbound) inTotes += t.lines.size();
        int robotHolding = (robot.line != null && robot.rec != null && robot.rec.pickDone == 0 && robot.state.ordinal() >= RobotState.TRANSFERRING.ordinal()) ? 1 : 0;
        int pickedFromOrders = 0; for (CustomerOrder o : orders) pickedFromOrders += o.picked;
        StringBuilder b = new StringBuilder();
        if (pickedFromOrders != stats.itemsPicked) b.append("picked mismatch; ");
        if (linesTotal != stats.itemsPicked + inTotes + pendingLines.size() + robotHolding) b.append("line balance mismatch; ");
        if (stats.picks.size() > stats.itemsPicked) b.append("pick records exceed picks; ");
        if (stats.totesDispatched != stats.totesReturned + inbound.size() + returning.size()) b.append("tote balance mismatch; ");
        return b.length() == 0 ? "OK" : b.toString();
    }
}

/** Optional callback for state changes (used by AnyLogic for tracing). */
public static interface EngineListener {
    void onRobotState(PickingEngine e, RobotState s);
}

// ======================================================================================
// ANIMATION GEOMETRY (pure functions; AnyLogic copies the values into shapes)
// ======================================================================================

public static class StationLayout {
    /** Polyline of the SKU conveyor loop in pixels: AS/RS output -> picking position -> AS/RS input (Figure 1). */
    public static final double[][] LOOP = {
        {120, 60}, {120, 250}, {200, 330}, {560, 330}, {640, 250}, {640, 60}
    };
    /** Fraction of the loop length at which the picking position lies (centre of the bottom straight). */
    public static final double PICK_FRACTION = 0.5;
    public static final double ROBOT_BASE_X = 380, ROBOT_BASE_Y = 430;
    public static final double CAMERA_X = 380, CAMERA_Y = 250;
    public static final double TES_X = 560, TES_Y = 420;
    public static final double ORDER_Y = 545;
    public static final double[] SLOT_X = {250, 380, 510};
    public static final double ORDER_ENTRY_X = 80, ORDER_EXIT_X = 700;

    private static double loopLength() {
        double L = 0;
        for (int i = 1; i < LOOP.length; i++) L += Math.hypot(LOOP[i][0] - LOOP[i - 1][0], LOOP[i][1] - LOOP[i - 1][1]);
        return L;
    }
    /** Point at fraction f (0..1) along the loop. */
    public static double[] loopPoint(double f) {
        double L = loopLength() * Math.max(0, Math.min(1, f));
        for (int i = 1; i < LOOP.length; i++) {
            double seg = Math.hypot(LOOP[i][0] - LOOP[i - 1][0], LOOP[i][1] - LOOP[i - 1][1]);
            if (L <= seg || i == LOOP.length - 1) {
                double u = seg > 0 ? Math.min(1, L / seg) : 0;
                return new double[] {LOOP[i - 1][0] + u * (LOOP[i][0] - LOOP[i - 1][0]), LOOP[i - 1][1] + u * (LOOP[i][1] - LOOP[i - 1][1])};
            }
            L -= seg;
        }
        return LOOP[LOOP.length - 1].clone();
    }
    /** Converts a tote's metre position (0 = AS/RS output) into a drawing fraction of the loop. */
    public static double toteFraction(SimConfig c, double metres) {
        if (metres <= c.inboundLength) return PICK_FRACTION * metres / c.inboundLength;
        return PICK_FRACTION + (1 - PICK_FRACTION) * Math.min(1, (metres - c.inboundLength) / Math.max(1e-9, c.returnLength));
    }

    /** Pixel position of an SKU tote at time t, with accumulation offsets for waiting totes. */
    public static double[] totePosition(PickingEngine e, SKUTote t, double tm) {
        double m = t.positionAt(tm);
        if (t.state == ToteState.ACCUMULATED || t.state == ToteState.IN_TRANSIT_TO_STATION) {
            int ahead = 0;
            for (SKUTote o : e.inbound) { if (o == t) break; if (o.state == ToteState.ACCUMULATED) ahead++; }
            double stop = e.cfg.inboundLength - e.cfg.totePitch * (1 + ahead);
            m = Math.min(m, Math.max(0, stop));
        }
        return loopPoint(toteFraction(e.cfg, m));
    }

    /** Robot tool-centre point (pixels) at time t, interpolated within the current phase. */
    public static double[] robotTool(PickingEngine e, double tm) {
        double[] idle = {ROBOT_BASE_X, ROBOT_BASE_Y - 60};
        double[] pick = loopPoint(PICK_FRACTION);
        double[] tes = {TES_X, TES_Y};
        double[] place = idle;
        if (e.robot.line != null && e.robot.line.order.slot >= 0) place = new double[] {SLOT_X[Math.min(SLOT_X.length - 1, e.robot.line.order.slot)], ORDER_Y};
        double p = e.robotPhaseProgress(tm);
        switch (e.robot.state) {
            case MOVING_TO_TES: return lerp(idle, tes, p);
            case EXCHANGING_GRIPPER: return tes;
            case RETURNING_FROM_TES: return lerp(tes, idle, p);
            case DETECTING: case SELECTING_PICK_POINT: case WAITING_FOR_SKU_TOTE: return idle;
            case PICKING: return lerp(idle, pick, Math.min(1, 2 * p));
            case TRANSFERRING: return lerp(pick, place, p);
            case PLACING: return place;
            case RETURNING_TO_IDLE: return lerp(place, idle, p);
            default: return idle;
        }
    }
    public static double[] lerp(double[] a, double[] b, double u) {
        return new double[] {a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u};
    }
    /** Two-link planar inverse kinematics (top view) for the arm drawing: returns {elbowX, elbowY}. */
    public static double[] elbow(double bx, double by, double tx, double ty, double l1, double l2) {
        double dx = tx - bx, dy = ty - by, d = Math.max(1e-6, Math.min(l1 + l2 - 1e-6, Math.hypot(dx, dy)));
        double a = Math.atan2(dy, dx);
        double c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d);
        double off = Math.acos(Math.max(-1, Math.min(1, c)));
        return new double[] {bx + l1 * Math.cos(a - off), by + l1 * Math.sin(a - off)};
    }
    /** Order tote position for slot s at time t. */
    public static double[] orderTotePosition(PickingEngine e, OrderTote s, double tm) {
        double x = SLOT_X[Math.min(SLOT_X.length - 1, s.slotIndex)];
        double u = s.stateEnd > s.stateStart ? Math.max(0, Math.min(1, (tm - s.stateStart) / (s.stateEnd - s.stateStart))) : 1;
        if (s.state == SlotState.EMPTY_TOTE_ARRIVING) return new double[] {ORDER_ENTRY_X + (x - ORDER_ENTRY_X) * u, ORDER_Y};
        if (s.state == SlotState.COMPLETED_LEAVING) return new double[] {x + (ORDER_EXIT_X - x) * u, ORDER_Y};
        return new double[] {x, ORDER_Y};
    }
}

// ======================================================================================
// SMALL UTILITIES
// ======================================================================================
public static double clamp01(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
public static String f4(double v) {
    if (Double.isNaN(v)) return "";
    return String.format(Locale.ROOT, "%.4f", v);
}

/** Mean, sample SD and 95% t-interval half-width of an array. */
public static double[] meanSdCi(double[] x) {
    int n = x.length;
    double m = 0; for (double v : x) m += v; m /= Math.max(1, n);
    double s = 0; for (double v : x) s += (v - m) * (v - m);
    double sd = n > 1 ? Math.sqrt(s / (n - 1)) : 0;
    double half = n > 1 ? tQuantile975(n - 1) * sd / Math.sqrt(n) : 0;
    return new double[] {m, sd, half};
}
/** Two-sided 95% Student-t quantile (table for df<=30, normal approximation above). */
public static double tQuantile975(int df) {
    double[] t = {12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131,
                  2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042};
    if (df <= 0) return Double.NaN;
    if (df <= 30) return t[df - 1];
    return 1.959964 + 2.37 / df;
}

/** Runs n paired replications (same seeds for both strategies). Returns results[strategy][rep]. */
public static RunResult[][] runPairedReplications(SimConfig base, int n, long firstSeed) {
    RunResult[][] out = new RunResult[2][n];
    for (int s = 0; s < 2; s++) {
        for (int r = 0; r < n; r++) {
            SimConfig c = base.copy();
            c.strategy = s == 0 ? SelectionStrategy.MIN_DETECTION_TIME : SelectionStrategy.MIN_GRIPPER_EXCHANGES;
            c.seed = firstSeed + r;
            out[s][r] = PickingEngine.create(c).runToEnd();
        }
    }
    return out;
}
// END-CORE
}
