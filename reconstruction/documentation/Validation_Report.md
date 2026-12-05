# Validation report

## 0. What was and was not tested

| Check | Environment | Result |
|---|---|---|
| Open, compile and run `RoboticBinPicking.alp` **in AnyLogic** | **Not done**: AnyLogic is not installed in the build environment | **Untested.** The first open in AnyLogic is the remaining verification step (see `User_Guide.md`, "If the model does not open") |
| Kernel `BinPickingCore.java` compiles (javac, `--release 11`) | OpenJDK 21 | Pass |
| Kernel unit and integration tests (`CoreTests`, 28 tests) | OpenJDK 21 | 28 passed, 0 failed |
| Every Java fragment of the ALP (26 functions, 60 value expressions, 23 colour expressions, 4 visibility conditions, 24 statement blocks, startup code, 32 parameter default values) compiles against stubs of the AnyLogic API it uses | `build/stubcheck/Main.java` | Pass |
| The AnyLogic-side functions run correctly with a simulated clock: engine ticks, animation updates, KPIs, comparative and sensitivity batches, CSV loading, retries | stub harness `main()` | Pass (all runs complete; conservation "OK") |
| ALP is well-formed XML | Python `xml.dom.minidom` | Pass |
| ALP element structure against real AnyLogic 8.9.x files | `tools/check_alp_schema.py` against 4 example models from The AnyLogic Company (Alpyne repository, saved with AnyLogic 8.9.3, 8.9.4 and 8.9.7) | 666 distinct 3-level element paths; 657 occur in the references. The other 9 are listed in §0.1 |
| Python and Java dataset generators | byte comparison for seeds 2026, 1, 7, 99, 123456 | Identical |
| End-to-end rebuild from a clean copy (`scripts/run_all.sh`) | OpenJDK 21, Python 3 | Pass; replication results reproduce exactly |

All simulation results in `results/` were produced by the Java kernel that is embedded in the ALP, run by `RunExperiments` outside AnyLogic. They are not outputs of an AnyLogic run.

### 0.1 Element paths not found verbatim in the reference files

* `BarChart/RecurrenceProperties/…` (6 paths). The only reference bar chart (AnyLogic 8.9.3) stores its sampling schedule directly, whereas every 8.9.7 chart and dataset in the references (TimePlot, TimeStackChart, DataSet) wraps it in `<RecurrenceProperties>`. The bar charts follow the 8.9.7 form. If AnyLogic rejects them, delete the 7 bar charts (the model does not depend on them) or re-insert bar charts from the palette.
* `Level/Presentation/Control[EditBox]` and `Control[RadioButtons]`. In the references these controls sit inside groups; here they sit directly on the level. The element itself is unchanged.
* `Presentation/Rectangle/VisibleCode`. In the references the same tag appears at the same position on Text, Oval, Polyline, Line and Group shapes.

## 1. Verification of model logic (kernel tests)

`model/java/CoreTests.java` checks the following:

* **Dataset.** It has exactly 500 items. Every item has at least one compatible gripper. The compatibility categories are balanced at 167/167/166 and all 7 gripper combinations occur. All probabilities lie in [0, 1] and all detection times are valid. Modes are assigned only to compatible grippers. A given seed reproduces the dataset, another seed changes it, and the CSV round trip is lossless.
* **Strategies.** Strategy 1 always returns the compatible gripper with the minimum detection time. Strategy 2 keeps a compatible mounted gripper and always returns a compatible gripper.
* **Ten seeds × two strategies, 400 orders each.** Every order completes, so there is no deadlock. Item conservation holds: order lines = items picked = pick records, and totes dispatched = totes returned + totes still on the loop. The exchange counter equals the number of gripper changes in the pick log, and exchange time = 10 s × count. An exchange happens exactly when the gripper changes, and strategy 2 changes only when the mounted gripper is incompatible. On identical inputs, strategy 1's average detection time is ≤ strategy 2's for every seed. Strategy 2 needs fewer exchanges in total.
* **Mutual exclusion.** The robot's state times sum to the run length, so the single robot never does two things at once, and utilisation lies in (0, 1]. Detection time in the pick log equals the camera total.
* **Edge cases.** Runs terminate with 1, 2 or 10 totes in the loop, zero durations, one order slot, Poisson arrivals, a 3-SKU population, each fixed initial gripper, the look-ahead variant and the retry extension. An invalid configuration is rejected.

## 2. Experimental reproduction (Table 1)

Setup: 30 paired replications per strategy, seeds 1–30. Each replication uses its own synthetic 500-item dataset and a stream of 1000 orders (uniform 1–5 items, mean 2994 picks, range 2922–3127); the two strategies get identical datasets and order streams. Results are in `results/strategy1_results.csv`, `results/strategy2_results.csv`, `results/comparative_results.csv` and `results/paired_differences.csv`. Values are means with 95 % t confidence intervals.

| Metric | Sim: min. detection | Sim: min. exchanges | Paper: min. detection | Paper: min. exchanges |
|---|---|---|---|---|
| Avg. item cycle time (s) = makespan / items | 20.79 [20.73, 20.85] | 18.34 [18.29, 18.38] | 39.31 | 38.17 |
| Picked items per hour | 173.2 [172.7, 173.7] | 196.3 [195.9, 196.8] | (94.3)* | (91.6)* |
| Completed orders per hour | 57.8 [57.5, 58.2] | 65.6 [65.2, 66.0] | 94.3 | 91.6 |
| Gripper exchanges per run | 1918.7 [1902.8, 1934.6] | 997.6 [987.6, 1007.6] | 1320 | 970 |
| Exchanges per picked item | 0.641 | 0.333 | n/a | n/a |
| Avg. detection time (s) | 3.877 [3.855, 3.898] | 4.502 [4.473, 4.530] | 3.91 | 4.29 |
| Robot utilisation | 0.9998 | 0.9997 | – | – |

\* The paper's row is labelled "orders per hour"; see §3.

Paired differences, strategy 2 relative to strategy 1:

| | Simulated | Paper |
|---|---|---|
| Reduction in gripper exchanges | 48.0 % [47.5, 48.5] | 26.5 % |
| Reduction in average cycle time | 11.8 % [11.6, 12.0] | 2.9 % |
| Increase in average detection time | +0.63 s (+16.1 %) | +0.38 s (+9.7 %) |

**Agreement.** The direction of every effect matches the paper. Minimising exchanges cuts exchanges, raises average detection time and shortens the cycle time. Average detection times are close to the published values: −0.9 % for strategy 1 and +4.9 % for strategy 2.

**Disagreement.**

1. The absolute cycle time is about half the published one: 20.8 s against 39.3 s.
2. The simulated strategies differ by 11.8 % rather than 2.9 %.
3. The exchange reduction is larger, 48 % rather than 26.5 %.

Absolute exchange counts cannot be compared because the paper does not report its run length (number of picks or orders).

### 2.1 Why the absolute cycle time differs

In the baseline the robot is busy 99.98 % of the time and the conveyor almost never makes it wait. The cycle per item is therefore detection (3.9 s) + pick (8 s) + return (2.5 s) + exchanges (0.64 × 10 s) = 20.8 s, which the simulation reproduces exactly. A 39 s cycle requires about 18 s per item that the paper's text does not describe.

`results/sensitivity_results.csv` contains an exploratory scenario (factor `supply_constrained_whatif`) in which only one SKU tote is in the loop at a time. The next tote is retrieved only after the previous one has gone, and the conveyor runs at 0.25 m/s. This scenario gives 39.07 s and 92.1 items/h for strategy 1, and 39.71 s and 90.7 items/h for strategy 2. That is the magnitude of Table 1, so a tote supply that does not overlap with robot work is one possible explanation. But in that scenario the strategies change order: minimising exchanges is 1.6 % slower, because the exchanges are hidden inside tote waiting time. This is a what-if result. It was not used to set the baseline, and it does not reproduce the paper's ranking.

### 2.2 Why the strategy gap differs

The gap is driven by exchange time. In the sensitivity sweep it grows linearly with the exchange duration: at 0 s, minimising exchanges is 4.4 % slower; at 20 s it is 20 % faster. A smaller published gap fits a station where part of the exchange time overlaps with other waiting. It also fits a minimal-exchange rule that removes fewer exchanges than the "keep a compatible mounted gripper" rule reconstructed here, since the paper reports a 26.5 % reduction against 48 % here. The paper does not specify its selection rule, tie-breaking or look-ahead (Sec. 3.4). An optional 5-item look-ahead variant (an extension) cuts exchanges further, to 0.296 per pick.

### 2.3 Detection-time agreement is sensitive to an assumption

The per-scan success probability is derived as count / 20 (assumption A2). With a denominator of 13.1, 20, 30 or 50, strategy 1's average detection time is 3.52, 3.88, 4.19 or 4.54 s. Under a Poisson "at least one detection" model it is 2.76 s. The close agreement in §2 therefore partly reflects the choice of 20 and is not independent evidence of validity. The denominator was fixed from tote-content reasoning before the comparison was run, and it is reported here so that readers do not over-weight that agreement.

## 3. Internal inconsistency in Table 1

* 3600 / 39.31 s = 91.58 per hour, which rounds to **91.6**: the value printed under *minimal gripper exchanges*.
* 3600 / 38.17 s = 94.31 per hour, which rounds to **94.3**: the value printed under *minimal detection time*.

So the "orders per hour" row equals 3600 / cycle time of the **other** column. This means two things:

1. The row is effectively items (or single-item orders) per hour, since a picks-per-hour rate is the reciprocal of a per-item cycle time.
2. One of the two rows has its columns swapped.

The text supports each row separately. The abstract and Sec. 5 report the 2.9 % cycle-time reduction for the minimal-exchange strategy, which is consistent with row 1. Sec. 4.2 says minimal detection time "achieves slightly higher orders per hour", which is consistent with row 2. Both rows cannot be right for the same run. The published values are kept exactly as printed in every file of this project. The comparison table above shows the simulated items per hour beside the published "orders per hour" and labels it accordingly. This project computes orders per hour (completed orders ÷ makespan) and items per hour (items ÷ makespan) independently, and they differ by the mean order size of 3.

## 4. Metric definitions used

* **D1. Average item cycle time** = makespan ÷ items picked (the mean time between picks).
* **D2. Average robot cycle time** = mean, over picks, of the time from the start of the robot's cycle for an item to its return to idle, including exchange, waiting, detection, pick and return. D1 and D2 agree to within 0.001 s here because the robot is the bottleneck.
* **D3. Average detection time** = total camera detection time ÷ number of detections. Without retries this equals the per-pick value.
* **D4. Orders per hour** = completed orders × 3600 ÷ makespan. **D5. Items per hour** = items × 3600 ÷ makespan.
* **D6. Gripper exchanges** counts changes of the mounted gripper only. The initial mount is not counted.
* **D7. Makespan** = time the last order is completed, measured from time zero.
* **D8. Robot utilisation** = time in any busy robot state ÷ makespan.

## 5. Sensitivity analysis (Experiment 4, beyond the paper)

The results are in `results/sensitivity_results.csv` and `results/figures/sensitivity_cycle_time.png`: 10 paired replications per level and 1000 orders per run.

* **Exchange time** (0, 5, 10, 15, 20 s). This is the dominant driver of the strategy ranking, with break-even between 0 and 5 s.
* **Pick time** (6–12 s). Both strategies shift by the same amount (2 s for each 2 s).
* **Detection time scale** (×0.5 to ×1.5). Cycle time rises about 1 s per +25 % for strategy 1 and about 1.1 s for strategy 2.
* **Occupancy.** All totes at 1/3, 2/3 or 3/3 give strategy 1 cycle times of 20.38, 20.77 and 21.16 s.
* **Success model.** See §2.3.
* **SKU concentration** (10, 50, 100 or 500 SKUs). Concentrated demand reduces exchanges under strategy 2.
* **Order size.** Per-item metrics are unchanged; exchanges scale with the number of picks.
* **Conveyor speed and totes in the loop.** These do not matter until the supply becomes the bottleneck (≤ 0.1 m/s, or 1 tote). At that point the strategy gap disappears.
* **Compatibility mix.** If all items are compatible with all three grippers, strategy 2 needs no exchanges.
