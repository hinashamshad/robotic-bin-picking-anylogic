# Assumptions and limitations

The paper describes the station, the lab data, the dataset method, the three reported times and the two strategies. It does not publish its AnyLogic model, its dataset, its order data or its run length. Everything below fills those gaps. Each assumption is a parameter that can be changed in AnyLogic or in `SimConfig`, and none was tuned to reproduce Table 1.

## Assumptions

| ID | Assumption | Why | Where it can be changed |
|---|---|---|---|
| A1 | Normal-mode values and all standard deviations come from Figures 3 and 4 | Not in the text; read exactly from the PDF's vector drawing | `DetectionParams.paperDefaults()` |
| A2 | Per-scan success probability = mean successful detections ÷ 20, with SD = count SD ÷ 20, clamped to [0, 1] | The paper reports counts, not probabilities, and does not give tote contents. A full tote of 30 items is assumed (mean 20 over the 1/3, 2/3, 3/3 levels); it must exceed about 21 (top of the vacuum error bar) | `successDenominator`, `successModelPoisson` |
| A3 | Detection mode per item and gripper: try fast with probability p_fast, else normal with p_normal, else slow | Sec. 3.2 says only that the speed is "determined probabilistically" from success rates; the cascade matches the adaptive-detection idea (escalate when the faster setting fails) | `DatasetGenerator.generate` |
| A4 | Occupancy scales the detection-time mean and SD by 0.90 / 1.00 / 1.10 for 1/3, 2/3, 3/3; each item gets a uniformly drawn occupancy | Sec. 5 says denser totes take longer, but only pooled values are reported; a mean factor of 1 keeps the pooled values | `occupancyTimeFactor`, `occupancyProbability` |
| A5 | Compatibility categories are exactly balanced (167/167/166); combinations are uniform within a category | Sec. 3.2: "uniformly distributed … balanced representation" | `compatibilityShare` |
| A6 | Each item–gripper pair keeps its dataset detection time at every pick | The paper's dataset assigns one time per item and gripper | `resampleDetectionTimeAtRuntime` |
| A7 | The 10 s exchange includes the moves to and from the TES; animation splits it 25/50/25 % | Avoids counting the moves twice | `exchange*Fraction` |
| A8 | The 8 s pick is split grasp 25 % / transfer 50 % / place 25 %; the SKU tote may leave after the grasp | Only the total is reported | `pick*Fraction`, `releaseToteAfterGrasp` |
| A9 | SKU totes: the AS/RS releases a tote instantly when one is needed (paper assumption). Up to 3 totes are in the loop, which is 6 m in and 6 m back at 0.5 m/s with a 0.8 m pitch, and accumulates in front of the picking position | Conveyor data are not reported; 3 totes as in Fig. 1 | conveyor parameters |
| A10 | Consecutive requests for the same SKU share one tote visit; the same SKU may otherwise be out more than once ("always available") | Sec. 3.3 | – |
| A11 | Three fixed order-tote positions. An empty tote travels to its position (1, 2, 3); a completed tote leaves in 3 s and is replaced | Fig. 1 shows three simultaneous orders; Fig. 2's "position 1→2→3" chain is read as the infeed path | order-conveyor parameters |
| A12 | 1000 orders in a backlog at time 0; order sizes uniform 1–5 with distinct SKUs; SKUs uniform over the 500 items | Not reported; the makespan objective of Sec. 2 implies a backlog | `numOrders`, `orderSize*`, `poissonOrderArrivals` |
| A13 | Order lines are served first come, first served in the order their tote reached its position (the SKU sequence) | The paper gives no sequencing rule; MILP sequencing is future work | – |
| A14 | Strategy 2 baseline keeps the mounted gripper whenever it is compatible, otherwise takes the compatible gripper with the shortest detection time | The paper gives no algorithm, tie-break or look-ahead. Look-ahead is an optional extension (`exchangeVariant = 1`) | `exchangeVariant`, `lookaheadHorizon` |
| A15 | The initial gripper is AUTO (the first item's choice) and is not counted as an exchange | – | `initialGripper` |
| A16 | No detection failures in the baseline, since the dataset already encodes the mode reached. Retry with Bernoulli success and a 5 s re-presentation penalty is an optional extension | Not described in the paper | `detectionRetryEnabled`, `maxDetectionRetries` |
| A17 | 30 paired replications; each seed gives its own dataset and order stream, identical for both strategies | Common random numbers | `numReplications`, `randomSeed` |

## Implementation choices

* **Logic in a Java kernel, not in Process Modeling or Material Handling Library blocks.** One robot sequences three coupled flows: SKU totes, order totes and gripper exchanges. A single event-driven state machine keeps that coordination exact. The same compiled code also runs outside AnyLogic, which made more than 1,000 test and experiment runs possible in an environment without AnyLogic. AnyLogic's clock drives the kernel through a dynamic event (`EngineTick`), so animation, charts and experiments are native AnyLogic.
* **No graphical statechart.** The robot's 13 operational states (plus FINISHED) are an explicit Java state machine (`RobotState`, `PickingEngine.onRobotPhaseEnd`). The model shows them as a live state diagram that highlights the active state. This is the "equivalent event-driven architecture" the brief allows; it was chosen because a statechart for AnyLogic 8.9.7 could not be checked against a reference file.
* **Suggested agent types are Java classes.** These are `SKUItem`, `SKUTote`, `OrderTote`, `RobotArm`, `ToolExchangeSystem`, `VisionSystem`, `OrderManager`, `StatisticsManager` and the enums. Animation is done with shape pools that the kernel's state positions.
* **The UR5e is drawn as a generic 2-link arm** from AnyLogic shapes, which also extrude in 3D, using planar inverse kinematics. No robot 3D asset ships with the model.
* **Replications run inside Main (Experiment 3 and 4), not in a Parameters Variation experiment.** The XML for that experiment type could not be checked against a reference file. `User_Guide.md` shows how to add one by hand in two minutes.

## Limitations

1. **The `.alp` file was not opened in AnyLogic** (see `Validation_Report.md` §0). Its structure follows real 8.9.x files element by element, and all of its Java was compiled against stubs. A first open may still show issues that only AnyLogic can reveal. The bar-chart sampling block is the least certain element.
2. **The model declares AnyLogic 8.9.7.** Older 8.9.x releases may warn or refuse the file, and AnyLogic 9 or AnyLogic Cloud have not been checked. Personal Learning Edition limits (such as model size or run time) may apply.
3. **The dataset is a synthetic approximation.** It is built from published summary statistics and is not the authors' dataset.
4. **Absolute cycle time and throughput do not reproduce Table 1.** See `Validation_Report.md` §2 for why: the paper does not describe what fills its ~39 s cycle.
5. **No physics.** There is no kinematics engine, grasp physics or vision model. Detection is represented by experimentally derived time and success statistics, as in the paper.
6. **Conveyor accumulation is simplified.** Indexing takes one pitch of travel from the accumulation point. Queued totes are drawn at pitch offsets, while their movement times use the head-of-queue rule.
7. **No MILP or other future-work optimisation** is included in the baseline, as requested.
