import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * Command-line runner for the BinPickingCore kernel (the same code that runs inside AnyLogic).
 *
 *   java RunExperiments dataset     <seed> <out.csv>
 *   java RunExperiments params      <outDir>
 *   java RunExperiments replicate   <reps> <firstSeed> <numOrders> <outDir>
 *   java RunExperiments sensitivity <reps> <firstSeed> <numOrders> <out.csv>
 *   java RunExperiments picklog     <seed> <numOrders> <outDir>
 */
public class RunExperiments {

    public static void main(String[] a) throws IOException {
        if (a.length == 0) { System.out.println("see class comment for usage"); return; }
        switch (a[0]) {
            case "dataset": writeDataset(Long.parseLong(a[1]), Paths.get(a[2])); break;
            case "params": writeParams(Paths.get(a[1])); break;
            case "replicate": replicate(Integer.parseInt(a[1]), Long.parseLong(a[2]), Integer.parseInt(a[3]), Paths.get(a[4])); break;
            case "sensitivity": sensitivity(Integer.parseInt(a[1]), Long.parseLong(a[2]), Integer.parseInt(a[3]), Paths.get(a[4])); break;
            case "picklog": picklog(Long.parseLong(a[1]), Integer.parseInt(a[2]), Paths.get(a[3])); break;
            default: throw new IllegalArgumentException("unknown command " + a[0]);
        }
    }

    static void write(Path p, List<String> lines) throws IOException {
        if (p.getParent() != null) Files.createDirectories(p.getParent());
        Files.write(p, lines, StandardCharsets.UTF_8);
        System.out.println("wrote " + p + " (" + (lines.size() - 1) + " rows)");
    }

    static void writeDataset(long seed, Path out) throws IOException {
        BinPickingCore.SimConfig c = new BinPickingCore.SimConfig();
        BinPickingCore.SKUItem[] items = BinPickingCore.DatasetGenerator.generate(c.numVirtualItems, seed, c.compatibilityShare, c.detection);
        List<String> l = new ArrayList<>();
        l.add(BinPickingCore.DatasetGenerator.csvHeader());
        for (BinPickingCore.SKUItem it : items) l.add(BinPickingCore.DatasetGenerator.csvRow(it));
        write(out, l);
    }

    static void writeParams(Path dir) throws IOException {
        BinPickingCore.DetectionParams d = BinPickingCore.DetectionParams.paperDefaults();
        String[] g = {"2F", "SG", "VAC"}, m = {"FAST", "NORMAL", "SLOW"};
        List<String> l = new ArrayList<>();
        l.add("gripper,mode,time_mean_s,time_mean_source,time_sd_s,time_sd_source,count_mean,count_mean_source,count_sd,count_sd_source,success_prob_mean,success_prob_sd,success_source");
        for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) {
            String tSrc = j == 1 ? "Figure 4 (vector-digitised)" : "Section 4.1 text (reported)";
            String cSrc = j == 1 ? "Figure 3 (vector-digitised)" : "Section 4.1 text (reported)";
            l.add(String.join(",", g[i], m[j], BinPickingCore.f4(d.timeMean[i][j]), tSrc, BinPickingCore.f4(d.timeSd[i][j]), "Figure 4 error bar (vector-digitised)",
                BinPickingCore.f4(d.countMean[i][j]), cSrc, BinPickingCore.f4(d.countSd[i][j]), "Figure 3 error bar (vector-digitised)",
                BinPickingCore.f4(d.successMean(i, j)), BinPickingCore.f4(d.successSd(i, j)), "ASSUMPTION: count / 20 items (configurable)"));
        }
        write(dir.resolve("detection_parameters.csv"), l);

        BinPickingCore.SimConfig c = new BinPickingCore.SimConfig();
        List<String> s = new ArrayList<>();
        s.add("parameter,value,unit,source,status");
        s.add("gripperExchangeTime," + c.gripperExchangeTime + ",s,Section 4.2,reported");
        s.add("pickTransferTime," + c.pickTransferTime + ",s,Section 4.2,reported");
        s.add("returnToIdleTime," + c.returnToIdleTime + ",s,Section 4.2,reported");
        s.add("numVirtualItems," + c.numVirtualItems + ",items,Section 3.2,reported");
        s.add("numGripperTypes,3,-,Section 3.1,reported");
        s.add("numDetectionModes,3,-,Section 2 / 3.1,reported");
        s.add("numOccupancyLevels,3,-,Section 3.1,reported");
        s.add("numStrategies,2,-,Section 3.4,reported");
        s.add("compatibilityShare,1/3 each,-,Section 3.2 (uniform),reported");
        s.add("numOrderSlots," + c.numOrderSlots + ",positions,Figures 1-2,reported (figure)");
        s.add("successDenominator," + d.successDenominator + ",items,-,assumption");
        s.add("occupancyTimeFactor,0.90/1.00/1.10,-,-,assumption");
        s.add("occupancyProbability,1/3 each,-,-,assumption");
        s.add("minDetectionTime," + d.minDetectionTime + ",s,-,assumption (physical validity)");
        s.add("exchangePhaseSplit,25%/50%/25%,-,-,assumption (animation/state statistics only)");
        s.add("pickPhaseSplit,25%/50%/25%,-,-,assumption (animation/state statistics only)");
        s.add("selectPickPointTime," + c.selectPickPointTime + ",s,-,assumption (not reported)");
        s.add("skuConveyorSpeed," + c.skuConveyorSpeed + ",m/s,-,assumption");
        s.add("inboundLength," + c.inboundLength + ",m,-,assumption");
        s.add("returnLength," + c.returnLength + ",m,-,assumption");
        s.add("totePitch," + c.totePitch + ",m,-,assumption");
        s.add("maxTotesInbound," + c.maxTotesInbound + ",totes,Figure 1 (three totes at the station),assumption");
        s.add("releaseToteAfterGrasp," + c.releaseToteAfterGrasp + ",-,-,assumption");
        s.add("orderConveyorSpeed," + c.orderConveyorSpeed + ",m/s,-,assumption");
        s.add("orderEntryDistance," + c.orderEntryDistance + ",m,-,assumption");
        s.add("orderSlotPitch," + c.orderSlotPitch + ",m,-,assumption");
        s.add("orderExitTime," + c.orderExitTime + ",s,-,assumption");
        s.add("numOrders," + c.numOrders + ",orders,-,assumption (run length)");
        s.add("orderSize," + c.orderSizeMin + "-" + c.orderSizeMax + ",items (uniform),-,assumption");
        s.add("orderArrivalMode," + c.orderArrivalMode + ",-,-,assumption (backlog = makespan objective of Section 2)");
        s.add("initialGripper,AUTO,-,-,assumption");
        s.add("detectionRetryEnabled," + c.detectionRetryEnabled + ",-,-,extension (off in baseline)");
        s.add("replications,30,runs,-,choice");
        write(dir.resolve("simulation_parameters.csv"), s);
    }

    static void replicate(int reps, long firstSeed, int numOrders, Path dir) throws IOException {
        BinPickingCore.SimConfig base = new BinPickingCore.SimConfig();
        base.numOrders = numOrders;
        BinPickingCore.RunResult[][] r = BinPickingCore.runPairedReplications(base, reps, firstSeed);
        for (int s = 0; s < 2; s++) {
            List<String> l = new ArrayList<>();
            l.add("replication," + BinPickingCore.RunResult.csvHeader());
            for (int i = 0; i < reps; i++) l.add((i + 1) + "," + r[s][i].csvRow());
            write(dir.resolve(s == 0 ? "strategy1_results.csv" : "strategy2_results.csv"), l);
        }
    }

    interface Mod { void apply(BinPickingCore.SimConfig c); }

    static void sensitivity(int reps, long firstSeed, int numOrders, Path out) throws IOException {
        LinkedHashMap<String, LinkedHashMap<String, Mod>> f = new LinkedHashMap<>();
        LinkedHashMap<String, Mod> m;
        m = new LinkedHashMap<>(); for (double v : new double[] {0, 5, 10, 15, 20}) m.put(fmt(v), c -> c.gripperExchangeTime = v); f.put("gripper_exchange_time_s", m);
        m = new LinkedHashMap<>(); for (double v : new double[] {6, 8, 10, 12}) m.put(fmt(v), c -> c.pickTransferTime = v); f.put("pick_transfer_time_s", m);
        m = new LinkedHashMap<>();
        String[] occ = {"all_1/3", "all_2/3", "all_3/3"};
        for (int k = 0; k < 3; k++) { final int kk = k; m.put(occ[k], c -> { c.detection.occupancyProbability = new double[3]; c.detection.occupancyProbability[kk] = 1; }); }
        m.put("uniform(baseline)", c -> {});
        m.put("no_occupancy_effect", c -> c.detection.occupancyTimeFactor = new double[] {1, 1, 1});
        f.put("tote_occupancy", m);
        m = new LinkedHashMap<>(); for (double v : new double[] {0.5, 0.75, 1.0, 1.25, 1.5}) m.put(fmt(v), c -> scaleTimes(c, v)); f.put("detection_time_scale", m);
        m = new LinkedHashMap<>();
        for (double v : new double[] {13.1, 20, 30, 50}) m.put("fraction/" + fmt(v), c -> c.detection.successDenominator = v);
        m.put("poisson_at_least_one", c -> c.detection.successModel = BinPickingCore.SuccessModel.POISSON_AT_LEAST_ONE);
        f.put("detection_success_model", m);
        m = new LinkedHashMap<>(); for (int v : new int[] {10, 50, 100, 500}) m.put("first_" + v + "_SKUs", c -> c.skuPopulation = v); f.put("sku_sequence_concentration", m);
        m = new LinkedHashMap<>();
        int[][] sizes = {{1, 1}, {1, 5}, {3, 8}, {5, 10}};
        for (int[] sz : sizes) m.put(sz[0] + "-" + sz[1], c -> { c.orderSizeMin = sz[0]; c.orderSizeMax = sz[1]; });
        f.put("order_size", m);
        m = new LinkedHashMap<>(); for (double v : new double[] {0.1, 0.25, 0.5, 1.0}) m.put(fmt(v), c -> { c.skuConveyorSpeed = v; c.orderConveyorSpeed = v; }); f.put("conveyor_speed_mps", m);
        m = new LinkedHashMap<>(); for (int v : new int[] {1, 2, 3, 5}) m.put(Integer.toString(v), c -> c.maxTotesInbound = v); f.put("max_totes_inbound", m);
        m = new LinkedHashMap<>();
        for (double v : new double[] {0.5, 0.3, 0.25, 0.2, 0.15}) m.put("K=1,v=" + fmt(v), c -> { c.maxTotesInbound = 1; c.skuConveyorSpeed = v; c.releaseToteAfterGrasp = false; });
        f.put("supply_constrained_whatif(exploratory)", m);
        m = new LinkedHashMap<>();
        m.put("single-heavy(0.6/0.2/0.2)", c -> c.compatibilityShare = new double[] {0.6, 0.2, 0.2});
        m.put("uniform(1/3 each)", c -> c.compatibilityShare = new double[] {1, 1, 1});
        m.put("multi-heavy(0.2/0.2/0.6)", c -> c.compatibilityShare = new double[] {0.2, 0.2, 0.6});
        m.put("all-three(0/0/1)", c -> c.compatibilityShare = new double[] {0, 0, 1});
        f.put("compatibility_distribution", m);
        m = new LinkedHashMap<>();
        m.put("retain_current(baseline)", c -> {});
        m.put("retain_current_lookahead5", c -> c.exchangeVariant = BinPickingCore.ExchangeVariant.RETAIN_CURRENT_LOOKAHEAD);
        f.put("min_exchange_variant(extension)", m);

        List<String> l = new ArrayList<>();
        l.add("factor,level,strategy,reps,avg_item_cycle_time_s,ci95,avg_robot_cycle_time_s,items_per_hour,orders_per_hour,gripper_exchanges,ci95_exchanges,exchanges_per_pick,avg_detection_time_s,robot_utilization,tote_wait_time_s");
        for (Map.Entry<String, LinkedHashMap<String, Mod>> fe : f.entrySet()) {
            for (Map.Entry<String, Mod> le : fe.getValue().entrySet()) {
                BinPickingCore.SimConfig base = new BinPickingCore.SimConfig();
                base.numOrders = numOrders;
                le.getValue().apply(base);
                BinPickingCore.RunResult[][] r = BinPickingCore.runPairedReplications(base, reps, firstSeed);
                for (int s = 0; s < 2; s++) {
                    double[] ct = new double[reps], rct = new double[reps], iph = new double[reps], oph = new double[reps], ex = new double[reps],
                        epp = new double[reps], det = new double[reps], ut = new double[reps], tw = new double[reps];
                    for (int i = 0; i < reps; i++) {
                        BinPickingCore.RunResult x = r[s][i];
                        if (!x.completed) throw new IllegalStateException("incomplete run in sensitivity " + fe.getKey() + "=" + le.getKey());
                        ct[i] = x.avgItemCycleTime; rct[i] = x.avgRobotCycleTime; iph[i] = x.itemsPerHour; oph[i] = x.ordersPerHour;
                        ex[i] = x.gripperExchanges; epp[i] = x.exchangesPerPick; det[i] = x.avgDetectionTime; ut[i] = x.robotUtilization; tw[i] = x.toteWaitTime;
                    }
                    double[] a = BinPickingCore.meanSdCi(ct), e = BinPickingCore.meanSdCi(ex);
                    l.add(String.join(",", fe.getKey(), "\"" + le.getKey() + "\"", s == 0 ? "MIN_DETECTION_TIME" : "MIN_GRIPPER_EXCHANGES", Integer.toString(reps),
                        BinPickingCore.f4(a[0]), BinPickingCore.f4(a[2]), BinPickingCore.f4(mean(rct)), BinPickingCore.f4(mean(iph)), BinPickingCore.f4(mean(oph)),
                        BinPickingCore.f4(e[0]), BinPickingCore.f4(e[2]), BinPickingCore.f4(mean(epp)), BinPickingCore.f4(mean(det)), BinPickingCore.f4(mean(ut)), BinPickingCore.f4(mean(tw))));
                }
            }
        }
        write(out, l);
    }

    static void scaleTimes(BinPickingCore.SimConfig c, double v) {
        for (int g = 0; g < 3; g++) for (int k = 0; k < 3; k++) { c.detection.timeMean[g][k] *= v; c.detection.timeSd[g][k] *= v; }
    }
    static double mean(double[] x) { double s = 0; for (double v : x) s += v; return s / x.length; }
    static String fmt(double v) { return v == Math.rint(v) ? Long.toString((long) v) : Double.toString(v); }

    static void picklog(long seed, int numOrders, Path dir) throws IOException {
        for (int s = 0; s < 2; s++) {
            BinPickingCore.SimConfig c = new BinPickingCore.SimConfig();
            c.seed = seed; c.numOrders = numOrders;
            c.strategy = s == 0 ? BinPickingCore.SelectionStrategy.MIN_DETECTION_TIME : BinPickingCore.SelectionStrategy.MIN_GRIPPER_EXCHANGES;
            BinPickingCore.PickingEngine e = BinPickingCore.PickingEngine.create(c);
            BinPickingCore.RunResult r = e.runToEnd();
            List<String> l = new ArrayList<>();
            l.add("seq,order_id,item_id,slot,gripper,mode,exchanged,cycle_start_s,wait_tote_s,detection_time_s,pick_done_s,cycle_end_s,attempts");
            for (BinPickingCore.PickRecord p : e.stats.picks)
                l.add(String.join(",", Integer.toString(p.seq), Integer.toString(p.orderId), Integer.toString(p.itemId), Integer.toString(p.slot + 1),
                    BinPickingCore.GripperType.of(p.gripper).code, BinPickingCore.DetectionMode.of(p.mode).name(), Boolean.toString(p.exchanged),
                    BinPickingCore.f4(p.cycleStart), BinPickingCore.f4(p.waitTote), BinPickingCore.f4(p.detectionTime), BinPickingCore.f4(p.pickDone),
                    BinPickingCore.f4(p.cycleEnd), Integer.toString(p.attempts)));
            String tag = s == 0 ? "strategy1" : "strategy2";
            write(dir.resolve(tag + "_picklog_seed" + seed + ".csv"), l);
            List<String> o = new ArrayList<>();
            o.add("completion_time_s,order_id,order_flow_time_s");
            for (double[] x : e.stats.orderCompletions) o.add(BinPickingCore.f4(x[0]) + "," + (int) x[1] + "," + BinPickingCore.f4(x[2]));
            write(dir.resolve(tag + "_order_completions_seed" + seed + ".csv"), o);
            List<String> st = new ArrayList<>();
            st.add("robot_state,time_s,share");
            for (BinPickingCore.RobotState rs : BinPickingCore.RobotState.values())
                st.add(rs.name() + "," + BinPickingCore.f4(e.stats.stateTime[rs.ordinal()]) + "," + BinPickingCore.f4(e.stats.stateTime[rs.ordinal()] / e.now));
            write(dir.resolve(tag + "_robot_states_seed" + seed + ".csv"), st);
            System.out.println(tag + " conservation: " + e.verifyConservation() + " | " + r.csvRow());
        }
    }
}
