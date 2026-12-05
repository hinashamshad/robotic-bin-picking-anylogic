# Robotic Bin Picking: AnyLogic reconstruction

![Robotic bin-picking station layout](results/figures/station_layout_preview.png)

## Documentation

- [Run the model and experiments](documentation/User_Guide.md)
- [Understand the event engine and AnyLogic interface](documentation/Model_Architecture.md)
- [Trace simulation inputs to their sources](documentation/Parameter_Traceability.md)
- [Review verification and benchmark comparisons](documentation/Validation_Report.md)
- [Review assumptions and limitations](documentation/Assumptions_and_Limitations.md)

This project is a discrete-event simulation of the robotic order-picking station in

> J. Marolt, P. Bencak, S. Mambayil, T. Lerher (2025). *Robotic Bin Picking with Adaptive Detection Time and Multi-Gripper Coordination.* IFAC-PapersOnLine 59-10, 1998–2003. doi:10.1016/j.ifacol.2025.09.336

The model has a UR5e robot, three grippers (two-finger, soft and vacuum) in a Tool Exchange System, and a Pickit camera with fast, normal and slow detection. An SKU tote loop runs from an AS/RS, and an order conveyor holds three order positions. The model implements both strategies of the paper, *minimal detection time* and *minimal number of gripper exchanges*, and the 500-item synthetic dataset.

## Status, in one paragraph

`model/RoboticBinPicking.alp` is a native AnyLogic 8.9.7 project file. Each XML element was copied from real 8.9.x files and adapted. All Java in the model was compiled and smoke-tested here, against stubs of the AnyLogic API it uses. **The file has not been opened in AnyLogic**, because AnyLogic was not available in the build environment, so the first open and build are still to be done. The simulation logic is a Java kernel embedded verbatim in the model. That kernel was compiled, passed 28 tests and produced every result in `results/` through a standalone runner. Those results are kernel runs, not AnyLogic runs.

## Structure

```
model/RoboticBinPicking.alp      AnyLogic project (Main agent, 4 experiments, 2D/3D, dashboard)
model/java/BinPickingCore.java   simulation kernel (embedded in Main's Additional class code)
model/java/CoreTests.java        28 verification tests
model/java/RunExperiments.java   command-line runner (dataset, replications, sensitivity, logs)
data/synthetic_items_500.csv     500 virtual items (seed 2026), a synthetic approximation
data/detection_parameters.csv    lab statistics per gripper and mode, with sources
data/simulation_parameters.csv   all other parameters, with status (reported / assumed)
data/figure3_figure4_vector_digitized.csv  values read from the PDF's vector drawing of Figures 3-4
scripts/generate_dataset.py      standalone generator (byte-identical to the Java one)
scripts/analyze_results.py       statistics, Table 1 comparison, figures
scripts/run_all.sh               rebuild and re-verify everything without AnyLogic
tools/build_alp.py               generates the .alp and the stub-compile harness
tools/check_alp_schema.py        compares the .alp's element structure with reference AnyLogic files
results/                         executed results (30 paired replications, sensitivity, logs, figures)
documentation/                   architecture, parameter traceability, assumptions, validation, user guide
```

## Quick start

* **AnyLogic**: open `model/RoboticBinPicking.alp`, build it, then run `Exp1_MinDetectionTime` or `Exp2_MinGripperExchanges` to watch a run, or `Exp3_Comparative` for the paired replications. See `documentation/User_Guide.md`.
* **Without AnyLogic**: run `bash scripts/run_all.sh`.

## Main results (30 paired replications, 1000 orders ≈ 3000 picks each; 95 % CI)

| Metric | Min. detection time | Min. gripper exchanges | Paper (Table 1) |
|---|---|---|---|
| Avg. item cycle time (s) | 20.79 [20.73, 20.85] | 18.34 [18.29, 18.38] | 39.31 / 38.17 |
| Avg. detection time (s) | 3.88 [3.85, 3.90] | 4.50 [4.47, 4.53] | 3.91 / 4.29 |
| Gripper exchanges per pick | 0.641 | 0.333 | n/a (run length not reported) |
| Exchange reduction, strategy 2 vs 1 | 48.0 % | | 26.5 % |
| Cycle-time reduction, strategy 2 vs 1 | 11.8 % | | 2.9 % |

The direction of every effect, and the average detection times, agree with the paper. The absolute cycle time and the size of the strategy gap do not, for reasons analysed in `documentation/Validation_Report.md`. That report also shows that the paper's "orders per hour" row equals 3600 ÷ cycle time of the *other* column, an internal inconsistency in Table 1. The published values are reproduced unchanged in every file.
