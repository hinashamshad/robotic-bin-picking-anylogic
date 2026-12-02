# AnyLogic implementation status

## Implemented

- The native project is `anylogic-model/RoboticBinPicking/RoboticBinPicking.alp` for AnyLogic 8.9.10.
- Main's startup action runs a finite paired custom discrete-event experiment: 20 replications (seeds 2025–2044), two policies, 600 SKU pick requests and 60 assumed ten-item orders per policy and replication.
- The system has one robot, an input conveyor delay, FIFO pick requests, conditional 10-second gripper exchanges, detection, 8-second pick/transfer, 2.5-second return, one retry after a failure, and three reusable order-tote positions. Order assignments cycle among three active tote slots; a position is released when its order's ten requested picks have been processed.
- Policy A selects the compatible gripper with the shortest sampled detection time. Policy B retains the mounted gripper whenever it is compatible; otherwise it selects the compatible gripper with the shortest sampled detection time.
- Each seed generates one shared SKU/occupancy/compatibility/random-success sequence used by both policies. The run records exchange counts, successful and failed picks, mean service-cycle time, throughput, utilization, waiting, detection time, average order completion time, system makespan and fully fulfilled orders.
- The model writes `results/anylogic_strategy_comparison.csv` at startup. The Chinese result report and chart are in `results/anylogic_strategy_comparison_summary.md` and `results/strategy_comparison.svg`.
- The experiment display title, console messages, CSV headers and strategy labels are in Chinese.
- The separate Chinese paper translation remains at `documentation/chinese_translation_final.docx` and `.md`.

## Source parameters and student assumptions

Paper parameters used directly: 10 s tool exchange, 8 s pick/transfer, 2.5 s post-process/return, and three order-tote positions. Approximate detection means were transcribed from the article's Figure 4.

The paper does not provide the full detection/success dataset. This experiment labels the detection-success probability matrix, ±10% detection-time variation, uniform low/medium/high occupancy mix, uniform one/two/three-gripper compatibility classes, 20-second mean exponential arrivals, 5-second conveyor transit, ten picks per order and one-retry rule as student assumptions. Seed, horizon, output definitions and all assumptions are recorded in the startup code, CSV and results summary. The AS/RS itself is excluded, consistent with the paper's station-level scope.

## Verification and limitations

- The model was built and run in AnyLogic 8.9.10. The current CSV contains 40 strategy-replication rows (20 paired seeds × 2 strategies), each with 600 picks and 60 orders.
- The experiment engine is handwritten discrete-event Java in Main startup code. The canvas Source → Delay → Queue → Delay → Sink flow is a visual/basic flow illustration and does not drive the two-policy output metrics.
- The finite experiment runs at startup; after it finishes, the visible demonstration flow continues with an unbounded source. Stop the viewer after observing it.
- The SKU dataset and gripper success probabilities are synthetic assumptions, not the authors' lab dataset. Do not claim exact replication or compare these outputs as though they were the authors' results.
- Failed items are retried once. An order is counted as fully fulfilled only if all ten picks succeeded; an order with a final failed pick is still counted as processed for completion-time reporting.
- This project now implements and compares both policies and reports student-model results, but remains a course-level station model rather than a validated industrial deployment or a full AS/RS simulation.

## Beginner run steps

1. Open `anylogic-model/RoboticBinPicking/RoboticBinPicking.alp` in AnyLogic 8.9.10.
2. Press **F7** to build. Check the Problems/Console views if a compiler message appears.
3. Press **F5** to open the experiment, then click **Play**. Main's startup code runs the paired experiments and writes the CSV.
4. Review `results/anylogic_strategy_comparison.csv` and `results/anylogic_strategy_comparison_summary.md`.
5. Stop the unbounded visual flow after observing the process diagram.
