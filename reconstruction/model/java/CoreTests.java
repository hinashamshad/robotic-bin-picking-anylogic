import java.util.*;

/** Verification tests for BinPickingCore (run: java CoreTests). Exits with status 1 on failure. */
public class CoreTests {
    static int passed = 0, failed = 0;
    static void check(boolean ok, String name) {
        if (ok) { passed++; System.out.println("PASS  " + name); }
        else { failed++; System.out.println("FAIL  " + name); }
    }

    public static void main(String[] a) {
        BinPickingCore.DetectionParams dp = BinPickingCore.DetectionParams.paperDefaults();

        // ---------- synthetic dataset ----------
        BinPickingCore.SKUItem[] items = BinPickingCore.DatasetGenerator.generate(500, 42, new double[] {1, 1, 1}, dp);
        check(items.length == 500, "dataset has exactly 500 items");
        int[] cat = new int[4]; boolean allCompat = true, probOk = true, timeOk = true, modeOk = true;
        for (BinPickingCore.SKUItem it : items) {
            cat[it.numCompatible]++;
            int c = 0; for (boolean b : it.compatible) if (b) c++;
            allCompat &= c >= 1 && c == it.numCompatible;
            for (int g = 0; g < 3; g++) if (it.compatible[g]) {
                for (int m = 0; m < 3; m++) probOk &= it.sampledSuccess[g][m] >= 0 && it.sampledSuccess[g][m] <= 1;
                timeOk &= it.detectionTime[g] >= dp.minDetectionTime && !Double.isNaN(it.detectionTime[g]);
                modeOk &= it.mode[g] >= 0 && it.mode[g] <= 2;
            } else { timeOk &= Double.isNaN(it.detectionTime[g]); modeOk &= it.mode[g] == -1; }
        }
        check(allCompat, "every item has >=1 compatible gripper");
        check(cat[1] == 167 && cat[2] == 167 && cat[3] == 166, "compatibility categories balanced 167/167/166 (got " + cat[1] + "/" + cat[2] + "/" + cat[3] + ")");
        check(probOk, "all sampled success probabilities in [0,1]");
        check(timeOk, "all detection times valid and >= minimum");
        check(modeOk, "detection modes assigned only to compatible grippers");
        BinPickingCore.SKUItem[] items2 = BinPickingCore.DatasetGenerator.generate(500, 42, new double[] {1, 1, 1}, dp);
        boolean same = true;
        for (int i = 0; i < 500; i++) same &= BinPickingCore.DatasetGenerator.csvRow(items[i]).equals(BinPickingCore.DatasetGenerator.csvRow(items2[i]));
        check(same, "dataset generation is reproducible for a fixed seed");
        BinPickingCore.SKUItem[] items3 = BinPickingCore.DatasetGenerator.generate(500, 43, new double[] {1, 1, 1}, dp);
        check(!BinPickingCore.DatasetGenerator.csvRow(items[0]).equals(BinPickingCore.DatasetGenerator.csvRow(items3[0]))
              || !BinPickingCore.DatasetGenerator.csvRow(items[1]).equals(BinPickingCore.DatasetGenerator.csvRow(items3[1])), "different seed gives a different dataset");
        List<String> lines = new ArrayList<String>();
        lines.add(BinPickingCore.DatasetGenerator.csvHeader());
        for (BinPickingCore.SKUItem it : items) lines.add(BinPickingCore.DatasetGenerator.csvRow(it));
        BinPickingCore.SKUItem[] parsed = BinPickingCore.DatasetGenerator.parseCsv(lines);
        boolean rt = parsed.length == 500;
        for (int i = 0; i < 500 && rt; i++) rt = BinPickingCore.DatasetGenerator.csvRow(parsed[i]).equals(lines.get(i + 1));
        check(rt, "CSV export/import round trip is lossless at 4 decimals");
        int[] combos = new int[8];
        for (BinPickingCore.SKUItem it : items) { int k = 0; for (int g = 0; g < 3; g++) if (it.compatible[g]) k |= 1 << g; combos[k]++; }
        check(combos[0] == 0 && combos[1] > 30 && combos[2] > 30 && combos[4] > 30 && combos[3] > 30 && combos[5] > 30 && combos[6] > 30 && combos[7] == 166,
              "all 7 gripper combinations occur " + Arrays.toString(combos));

        // ---------- strategy selection ----------
        BinPickingCore.SimConfig cfg = new BinPickingCore.SimConfig();
        cfg.seed = 7; cfg.numOrders = 300;
        BinPickingCore.PickingEngine e = BinPickingCore.PickingEngine.create(cfg);
        boolean argmin = true;
        for (BinPickingCore.SKUItem it : e.items) {
            int g = e.selectMinimumDetectionTimeGripper(it);
            for (int h = 0; h < 3; h++) if (it.compatible[h]) argmin &= it.detectionTime[g] <= it.detectionTime[h];
            argmin &= it.compatible[g];
        }
        check(argmin, "strategy 1 selects the compatible gripper with minimal detection time");
        BinPickingCore.SimConfig c2 = cfg.copy(); c2.strategy = BinPickingCore.SelectionStrategy.MIN_GRIPPER_EXCHANGES;
        BinPickingCore.PickingEngine e2 = BinPickingCore.PickingEngine.create(c2);
        boolean retain = true;
        for (int g = 0; g < 3; g++) {
            e2.tes.mounted = g;
            for (BinPickingCore.SKUItem it : e2.items) {
                int s = e2.selectMinimumExchangeGripper(it);
                retain &= it.compatible[s];
                if (it.compatible[g]) retain &= s == g;
            }
        }
        check(retain, "strategy 2 keeps a compatible mounted gripper and always returns a compatible one");

        // ---------- full runs, both strategies, several seeds ----------
        boolean allOk = true, detOrder = true, exchCount = true, exchRule = true, terminated = true, flowOk = true;
        double exS1 = 0, exS2 = 0;
        for (long seed = 1; seed <= 10; seed++) {
            BinPickingCore.RunResult[] rr = new BinPickingCore.RunResult[2];
            for (int s = 0; s < 2; s++) {
                BinPickingCore.SimConfig c = new BinPickingCore.SimConfig();
                c.seed = seed; c.numOrders = 400;
                c.strategy = s == 0 ? BinPickingCore.SelectionStrategy.MIN_DETECTION_TIME : BinPickingCore.SelectionStrategy.MIN_GRIPPER_EXCHANGES;
                BinPickingCore.PickingEngine en = BinPickingCore.PickingEngine.create(c);
                BinPickingCore.RunResult r = en.runToEnd();
                rr[s] = r;
                int nLines = 0; for (BinPickingCore.CustomerOrder o : en.orders) nLines += o.itemIndex.length;
                terminated &= r.completed && r.ordersCompleted == 400;
                allOk &= "OK".equals(en.verifyConservation()) && r.itemsPicked == nLines && en.stats.picks.size() == nLines;
                allOk &= en.stats.totesDispatched == en.stats.totesReturned + en.returning.size() + en.inbound.size();
                int ex = 0; int prev = -1; boolean rule = true;
                for (BinPickingCore.PickRecord p : en.stats.picks) {
                    if (p.exchanged) ex++;
                    if (prev >= 0) rule &= p.exchanged == (p.gripper != prev);
                    if (s == 1 && p.exchanged) rule &= !en.items[p.itemId - 1].compatible[prev];
                    prev = p.gripper;
                }
                exchCount &= ex == r.gripperExchanges && Math.abs(r.totalExchangeTime - 10.0 * ex) < 1e-6;
                exchRule &= rule;
                for (BinPickingCore.PickRecord p : en.stats.picks) flowOk &= p.pickDone >= p.cycleStart && p.detectionTime > 0;
            }
            detOrder &= rr[0].avgDetectionTime <= rr[1].avgDetectionTime + 1e-12;
            exS1 += rr[0].gripperExchanges; exS2 += rr[1].gripperExchanges;
        }
        check(terminated, "all runs complete every order (no deadlock)");
        check(allOk, "conservation: lines enqueued = items picked = pick records; totes dispatched = returned + still on the return conveyor");
        check(exchCount, "exchange counter equals gripper changes in the pick log; exchange time = 10 s x count");
        check(exchRule, "an exchange occurs exactly when the gripper changes; strategy 2 only exchanges when the mounted gripper is incompatible");
        check(flowOk, "pick records are time-consistent");
        check(detOrder, "strategy 1 average detection time <= strategy 2 on identical inputs (all 10 seeds)");
        check(exS2 < exS1, "strategy 2 needs fewer exchanges than strategy 1 in total over 10 seeds (" + exS2 + " vs " + exS1 + ")");

        // ---------- reproducibility of runs ----------
        BinPickingCore.SimConfig cr = new BinPickingCore.SimConfig(); cr.seed = 5; cr.numOrders = 200;
        String r1 = BinPickingCore.PickingEngine.create(cr).runToEnd().csvRow();
        String r2 = BinPickingCore.PickingEngine.create(cr.copy()).runToEnd().csvRow();
        check(r1.equals(r2), "a run is exactly reproducible for a fixed seed");

        // ---------- edge cases ----------
        boolean edges = true;
        int[] ks = {1, 2, 10};
        for (int k : ks) {
            BinPickingCore.SimConfig c = new BinPickingCore.SimConfig(); c.numOrders = 100; c.maxTotesInbound = k;
            edges &= BinPickingCore.PickingEngine.create(c).runToEnd().completed;
        }
        BinPickingCore.SimConfig cz = new BinPickingCore.SimConfig(); cz.numOrders = 100; cz.gripperExchangeTime = 0; cz.returnToIdleTime = 0; cz.releaseToteAfterGrasp = false;
        edges &= BinPickingCore.PickingEngine.create(cz).runToEnd().completed;
        BinPickingCore.SimConfig c1 = new BinPickingCore.SimConfig(); c1.numOrders = 100; c1.numOrderSlots = 1; c1.orderSizeMin = 1; c1.orderSizeMax = 1;
        edges &= BinPickingCore.PickingEngine.create(c1).runToEnd().completed;
        BinPickingCore.SimConfig cp = new BinPickingCore.SimConfig(); cp.numOrders = 100; cp.orderArrivalMode = BinPickingCore.OrderArrivalMode.POISSON; cp.orderArrivalRatePerHour = 30;
        BinPickingCore.RunResult rp = BinPickingCore.PickingEngine.create(cp).runToEnd();
        edges &= rp.completed;
        BinPickingCore.SimConfig cs = new BinPickingCore.SimConfig(); cs.numOrders = 100; cs.skuPopulation = 3; cs.orderSizeMax = 3;
        edges &= BinPickingCore.PickingEngine.create(cs).runToEnd().completed;
        for (int g = 0; g < 3; g++) { BinPickingCore.SimConfig ci = new BinPickingCore.SimConfig(); ci.numOrders = 50; ci.initialGripper = g; edges &= BinPickingCore.PickingEngine.create(ci).runToEnd().completed; }
        BinPickingCore.SimConfig cl = new BinPickingCore.SimConfig(); cl.numOrders = 200; cl.strategy = BinPickingCore.SelectionStrategy.MIN_GRIPPER_EXCHANGES; cl.exchangeVariant = BinPickingCore.ExchangeVariant.RETAIN_CURRENT_LOOKAHEAD;
        edges &= BinPickingCore.PickingEngine.create(cl).runToEnd().completed;
        check(edges, "edge cases terminate: K=1/2/10 totes, zero durations, one slot, Poisson arrivals, 3-SKU population, fixed initial gripper, look-ahead variant");
        check(rp.makespan > 100 * 3600.0 / 30 * 0.5, "Poisson arrivals: makespan reflects the arrival process");

        BinPickingCore.SimConfig cf = new BinPickingCore.SimConfig(); cf.numOrders = 200; cf.detectionRetryEnabled = true;
        BinPickingCore.RunResult rf = BinPickingCore.PickingEngine.create(cf).runToEnd();
        check(rf.completed && rf.detectionFailures > 0 && rf.detectionRetries > 0, "retry extension produces failures/retries and still completes (" + rf.detectionFailures + " failures)");

        boolean invalid = false;
        try { BinPickingCore.SimConfig bad = new BinPickingCore.SimConfig(); bad.skuConveyorSpeed = 0; BinPickingCore.PickingEngine.create(bad); }
        catch (IllegalArgumentException ex) { invalid = true; }
        check(invalid, "invalid configuration is rejected");

        // ---------- robot never does two things at once: state time adds up ----------
        BinPickingCore.SimConfig cu = new BinPickingCore.SimConfig(); cu.numOrders = 300;
        BinPickingCore.PickingEngine eu = BinPickingCore.PickingEngine.create(cu);
        BinPickingCore.RunResult ru = eu.runToEnd();
        double sum = 0; for (double v : eu.stats.stateTime) sum += v;
        check(Math.abs(sum - eu.now) < 1e-6, "robot state times sum to the run length (single exclusive robot)");
        check(ru.robotUtilization > 0 && ru.robotUtilization <= 1, "robot utilisation in (0,1]");
        double expectedPhase = 0;
        for (BinPickingCore.PickRecord p : eu.stats.picks) expectedPhase += p.detectionTime;
        check(Math.abs(expectedPhase - eu.vision.detectionTimeTotal) < 1e-6, "detection time in pick log equals camera total");

        // ---------- animation geometry sanity ----------
        double[] p0 = BinPickingCore.StationLayout.loopPoint(0), p1 = BinPickingCore.StationLayout.loopPoint(1);
        check(p0[0] == 120 && p0[1] == 60 && p1[0] == 640 && p1[1] == 60, "conveyor loop geometry endpoints");

        System.out.println("\n" + passed + " passed, " + failed + " failed");
        if (failed > 0) System.exit(1);
    }
}
