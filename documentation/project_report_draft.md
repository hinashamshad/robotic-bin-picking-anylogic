# Robotic Bin Picking with Adaptive Detection Time and Multi-Gripper Coordination

**Discrete Simulation final examination project — implementation report draft**

**Implementation status:** A paired finite experiment is implemented in the AnyLogic 8.9.10 model's Main startup Java code and was run in the AnyLogic simulation viewer. The raw 40-row replication file, Chinese result summary and chart are saved under `results/`. This is a student model with stated assumptions, not an exact replication of the authors' unavailable synthetic dataset.

## 1. Introduction

Warehouses face pressure to prepare orders quickly while labor, product variety and handling complexity increase. Robotic bin picking automates the transfer of randomly arranged items from a stock keeping unit (SKU) tote into an order tote. The selected paper studies how vision detection settings and the choice among several grippers affect a robotic picking station.

## 2. Research background and problem

A picking cycle depends on object detection, gripper compatibility, tool changes, robot motion and successful placement. A fast detection setting can shorten the camera stage but may identify fewer pickable objects. A gripper that suits one item may be unsuitable for another, which can require a trip to the tool exchange system (TES). The paper compares a policy that minimizes detection time with one that minimizes gripper exchanges.

## 3. Research objective and question

The published study evaluates operational performance under two gripper-selection policies using laboratory measurements and an AnyLogic simulation. The course project adopts this question: **How do adaptive detection time and multi-gripper coordination strategies affect the operational efficiency of a robotic bin-picking system?**

## 4. Literature and contribution

The article situates its work among studies of 3D vision, grasp planning, robot motion, gripper design and warehouse order picking. Its contribution is a station-level comparison that combines measurements for three grippers and several detection modes with a simulation of SKU and order-tote flows. The work does not model the internal AS/RS operation because the simulation assumes SKU totes remain available.

## 5. System and process

The reported equipment includes a UR5e robot arm, a stationary Pickit M-HD2 3D vision system and three grippers: Soft Robotics mGrip P2 flexible two-finger gripper, Robotiq FT-85 parallel two-finger gripper, and Robotiq EPick vacuum gripper. SKU totes arrive on a conveyor loop. A separate conveyor presents order totes at three positions. The camera identifies pickable items, compatibility constrains gripper choice, and the robot exchanges tools at the TES when needed before picking and transferring the item.

```text
SKU totes (AS/RS assumed available)
          ↓ conveyor loop
   camera detects pickable item
          ↓ choose compatible gripper / detection setting
   TES exchange only if required
          ↓ robot pick and transfer
   order tote on separate conveyor
          ↓ order complete; robot returns idle
```

## 6. Experimental and simulation methodology

The laboratory factors include three grippers, fast/normal/slow detection settings, and tote occupancies of one-third, two-thirds and full. The paper describes 10 series of five trials, or 50 tests per gripper and occupancy level. The authors construct a synthetic set of 500 virtual items with compatibility to one, two or all three grippers assigned uniformly. Detection times and success rates are modeled with normal distributions parameterized by laboratory means and standard deviations.

The paper reports 10 s tool exchange, 8 s pick-and-transfer and 2.5 s post-processing/return-to-idle. It does not publish the complete virtual-item dataset or a fully tabulated set of all detection and success observations. Figure 4 detection means therefore have to be read approximately; the paper's lab data cannot be reproduced exactly from the article alone.

## 7. Student model implementation

The native model is `anylogic-model/RoboticBinPicking/RoboticBinPicking.alp`. Main's startup Java action runs a custom, finite single-station discrete-event experiment. For each of 20 seeds (2025–2044), it generates 600 SKU pick requests, a common arrival stream and item properties, then runs both strategies on the same generated inputs. It groups the 600 requests into 60 student-assumed orders of 10 picks and maps those orders to three reusable tote positions.

For each request, the model samples an occupancy level and maps low/medium/high occupancy to fast/normal/slow detection. Strategy A chooses the compatible gripper with the shortest sampled detection time. Strategy B reuses the currently mounted gripper whenever compatible; otherwise it chooses the compatible gripper with the shortest detection time. Tool exchange adds 10 seconds only when the mounted gripper changes. Each attempt includes detection, the paper's 8-second pick/transfer and 2.5-second return. A failed attempt is retried once; a second failure is counted as a failed pick. An order is fully fulfilled only if all its ten requests succeed.

The experiment records exchange count, successful and failed picks, mean service cycle, pick throughput, robot utilization, waiting time after conveyor arrival, mean detection time including retries, mean order completion time, overall makespan and fully fulfilled orders. The raw output is `results/anylogic_strategy_comparison.csv`; the Chinese report and comparison chart are `results/anylogic_strategy_comparison_summary.md` and `results/strategy_comparison.svg`.

The canvas also retains a Source → conveyor delay → order-tote queue → station delay → Sink flow to illustrate the basic architecture. **That visible Process Modeling Library flow is separate from the Java experiment logic and does not produce the two-policy metrics.** The Java algorithm is the custom discrete-event engine inside AnyLogic for this course-level implementation.

### Student assumptions

- Mean exponential SKU interarrival time: 20 seconds (0.05 requests/second); conveyor transit: 5 seconds.
- Ten requested picks per order; three tote slots are taken from the paper, while order size is a student assumption.
- The full laboratory success dataset is unavailable. Detection-success probabilities by detection mode and gripper, uniform occupancy/compatibility category draws, and ±10% item detection-time variation are student assumptions.
- Failed picks receive one retry. Random seeds 2025–2044 are paired across policies; the experiment has no warm-up because it is a finite batch.
- The AS/RS itself is excluded, in line with the paper's station-level assumption that SKU totes are available.

All source statuses and parameter notes are recorded in `simulation-data/model_parameters.csv`.

## 8. Published results

The values below are transcribed from the article's Table 1. They are **the authors' reported results**, not output from the student's AnyLogic model.

| Measure | Minimum detection time | Minimum gripper exchanges |
|---|---:|---:|
| Average cycle time (s) | 39.31 | 38.17 |
| Orders per hour | 94.3 | 91.6 |
| Gripper exchanges | 1,320 | 970 |
| Average detection time (s) | 3.91 | 4.29 |

The minimum-exchange policy lowers the reported exchange count by about 26.5% relative to 1,320. Table 1 shows a shorter cycle time for that policy, while it shows a higher order rate for the minimum-detection policy. The discussion describes an approximately 2.9% performance improvement without a direction that cleanly resolves the table's mixed result. This interpretive inconsistency is preserved rather than resolved by the student model.

## 9. Student results and analysis

The following are student-model outputs, summarized over 20 paired replications as mean ± sample standard deviation.

| Metric | A: minimum detection | B: minimum exchanges |
|---|---:|---:|
| Gripper exchanges | 299.40 ± 11.08 | 197.05 ± 11.66 |
| Mean pick service cycle (s/request) | 21.76 ± 0.32 | 20.50 ± 0.29 |
| Successful picks per hour | 156.97 ± 3.33 | 164.87 ± 3.58 |
| Robot utilization | 98.48% ± 1.34% | 97.31% ± 2.01% |
| Mean waiting after conveyor arrival (s/request) | 642.02 ± 256.32 | 368.33 ± 204.54 |
| Mean detection time including retries (s/request) | 4.57 ± 0.07 | 5.06 ± 0.11 |
| Mean order completion time (s/order) | 1,230.67 ± 243.56 | 941.94 ± 190.95 |
| Fully fulfilled orders (out of 60) | 41.20 ± 3.68 | 41.90 ± 3.37 |

Under these assumptions, strategy B reduced tool exchanges and waiting, and it had higher pick throughput despite its longer detection time. This follows from the 10-second exchange penalty and the high-load arrival setting. The near-saturated utilization and long waiting times are specific to the chosen 20-second mean arrival interval. These values should not be compared directly with the paper's table because the experiment uses assumed success rates, a student order size and synthetic item compatibility.

## 10. Limitations

The paper does not expose all raw laboratory observations or item-level inputs. Student assumptions influence pick success, arrival pressure, orders and tote reuse. The experiment is custom discrete-event Java code within AnyLogic; the visible process blocks are only an architecture illustration. The model excludes internal AS/RS logic and robot motion geometry. It is a manageable course simulation, not a validated industrial model or exact replication. The source paper's own discussion/table direction ambiguity also remains.

## 11. Conclusion and future work

This AnyLogic project now implements and runs a controlled comparison of minimum-detection and minimum-exchange heuristics, records order and pick outcomes, and writes reproducible replication data. Results show how, under the stated student assumptions, reducing tool changes can offset longer detection time. Further work should replace assumed success data with the authors' laboratory dataset if obtained, validate item/order sequencing, and build a fully visual Process Modeling Library implementation whose blocks themselves drive the policy experiment.

## References

Marolt, J., Bencak, P., Mambayil, S., & Lerher, T. (2025). Robotic Bin Picking with Adaptive Detection Time and Multi-Gripper Coordination. *IFAC-PapersOnLine, 59*(10), 1998–2003. https://doi.org/10.1016/j.ifacol.2025.09.336
