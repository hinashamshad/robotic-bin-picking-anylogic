# User guide

## 1. Requirements

* AnyLogic 8.9.x. The file declares 8.9.7; use 8.9.7 or newer if you can. Personal Learning Edition is enough to try the model, subject to its own limits.
* Optional, to rebuild results outside AnyLogic: a JDK 11+ and Python 3 with numpy, pandas, scipy and matplotlib.

## 2. Open the model

1. Unzip `Robotic_Bin_Picking_AnyLogic.zip`. Keep the folder structure: the model reads `../data/` and writes to `../results/`, relative to `model/`.
2. In AnyLogic choose **File → Open** and select `model/RoboticBinPicking.alp`.
3. In the Projects tree, right-click the model and choose **Build**. The build compiles the Java that is embedded in Main.

## 3. Experiments

| Experiment | What it does |
|---|---|
| `Exp1_MinDetectionTime` | Animated run of strategy 1 (1000 orders, seed 2026). It pauses when all orders are done and prints the result row to the console |
| `Exp2_MinGripperExchanges` | The same run with strategy 2 |
| `Exp3_Comparative` | At start-up, runs 30 paired replications of both strategies (seeds 2026–2055) without animation, shows the comparison with Table 1 on the **Results** view, writes `results/anylogic_strategy{1,2}_results.csv`, then starts an animated run |
| `Exp4_Sensitivity` | One-factor sweeps (exchange time, pick time, detection-time scale, conveyor speed, totes in the loop) with 10 paired runs per level; writes `results/anylogic_sensitivity_results.csv` |

The model's time unit is the second. Run with the toolbar's run button, or with the model's own buttons (Run, Pause, Speed ×1 to ×1000).

## 4. Views and controls

* **Station 2D** (top-left buttons). This is the Figure 1 layout: AS/RS out and in, the SKU loop, the picking position, the camera with its detection cone, the UR5e arm, the Tool Exchange System with three grippers, and the order conveyor with three positions. The tote at the picking position turns yellow. The tool takes the colour of the mounted gripper (2F red, SG purple, VAC orange), and that gripper disappears from the rack while it is mounted.
* **3D view.** The same shapes extruded. Drag to rotate, scroll to zoom.
* **Dashboard & charts.** Live KPIs: strategy, clock, mounted gripper, detection mode, robot state, items, orders, cycle time, orders and items per hour, exchanges, average detection time, total exchange time, utilisation, tote waiting, failures and retries, and work in progress. Also a live robot state diagram, controls, time plots (progress, throughput) and bar charts (robot activity, picks per gripper).
* **Controls.** Strategy, seed, number of orders, exchange time, pick time, conveyor speed, totes in the loop, detection-time scale and the retry extension. Press **Apply & restart** to apply them. Other buttons export results and run the comparative or sensitivity batch.
* **Results.** Text and bar charts comparing the simulated strategies with Table 1 after a batch run.

Every input is also a parameter of Main (see the parameter list in `Parameter_Traceability.md`), so you can set it on any experiment's page.

## 5. Change the model

* **Kernel logic** (strategies, conveyor, robot states) is in Main → *Additional class code*. You can edit it in AnyLogic. To keep the standalone tools in step, edit `model/java/BinPickingCore.java` instead and regenerate the model with `python3 tools/build_alp.py`. Regenerating overwrites the `.alp`, so copy edits you made in AnyLogic back first.
* **Parameters**: edit the `DetectionParams.paperDefaults()` values, or set the Main parameters.
* **Dataset**: set `datasetFromFile = true` to load `data/synthetic_items_500.csv`. Otherwise the dataset is generated in-model from `randomSeed`; seed 2026 gives exactly the shipped CSV.
* **Native Parameters Variation experiment** (optional). Choose New → Experiment → Parameters Variation with Main as the top agent. Vary `randomSeed` from 1 to 30 and `strategyNumber` over 1 and 2, with `experimentMode = 0` and `pauseWhenFinished = false`. In *After simulation run*, collect `root.station.results()`. To make each run stop, add `finishSimulation();` at the end of Main's `onEngineFinished()`.

## 6. Reproduce the results outside AnyLogic

```
bash scripts/run_all.sh
```

This compiles the kernel, runs the 28 tests, regenerates the dataset (Java and Python, then compares them), runs the 30 paired replications and the sensitivity sweep, writes the pick logs, runs `scripts/analyze_results.py` (statistics and figures), regenerates the `.alp`, and compiles and smoke-tests all Java in the model against AnyLogic API stubs.

## 7. If the model does not open or build

The file has not yet been opened in AnyLogic (see `Validation_Report.md` §0).

* **"Created by a newer version".** Use AnyLogic 8.9.7 or newer.
* **Load error near a `BarChart`.** This is the least certain element of the file. Delete the `<BarChart>` blocks from the `.alp` in a text editor; the model works without them. Then add bar charts from the Analysis palette, using expressions such as `robotActivity(0)` or `cmpMean[0][0]`.
* **Compile error in a function.** Every function and expression compiled against stubs, so an error points to a difference between the stubs and the real AnyLogic API. The likely suspects are `ShapeGroup` (the type of a group) and `getEngine().setRealTimeScale(...)`. Edit the line in AnyLogic and rebuild.
* **Nothing moves.** Make sure the experiment runs in real-time mode with a scale above 0, and that `experimentMode` is 0 for an animated run.

Please send back any error text: fixing the generator fixes the model.
