# Model architecture

## 1. Layers

```
RoboticBinPicking.alp (AnyLogic 8.9.7, time unit = second)
└── Agent type Main
    ├── Additional class code ← model/java/BinPickingCore.java (BEGIN-CORE … END-CORE, verbatim)
    │     enums   GripperType, DetectionMode, OccupancyLevel, SelectionStrategy, ExchangeVariant,
    │             SuccessModel, OrderArrivalMode, RobotState, ToteState, SlotState
    │     data    DetectionParams (experimental parameter database), SimConfig, SKUItem,
    │             CustomerOrder, OrderLine, SKUTote, OrderTote, PickRecord, RunResult
    │     logic   DatasetGenerator, OrderManager, ToolExchangeSystem, VisionSystem, RobotArm,
    │             StatisticsManager, PickingEngine (future-event list + robot state machine),
    │             StationLayout (animation geometry), runPairedReplications, meanSdCi
    ├── Parameters (32)    strategy, seed, times, conveyor, detection assumptions, experiment mode …
    ├── Variables          station (PickingEngine), engineT0, engineGeneration, UI variables, batch results
    ├── Dynamic event      EngineTick(gen): advances the kernel to time() and re-schedules itself
    ├── Cyclic event       animationTick (every animationStep s): updateAnimation()
    ├── Functions (26)     buildConfig, generateSyntheticDataset, resetSimulation, scheduleNextEngineEvent,
    │                      onEngineTick, onEngineFinished, checkGripperCompatibility, calculateCycleTime,
    │                      calculateThroughput, kpi/kpiText, robotActivity, updateAnimation,
    │                      exportSimulationResults, runComparativeExperiment, runSensitivityExperiment,
    │                      resetSimulationStatistics, shape/label/colour helpers
    ├── Presentation       station 2D+3D (Figure 1 layout), live robot state diagram, dashboard,
    │                      controls, time plots, bar charts, results page, 3D window + camera
    └── View areas         viewStation, view3D, viewDashboard, viewResults
Experiments: Exp1_MinDetectionTime, Exp2_MinGripperExchanges, Exp3_Comparative, Exp4_Sensitivity
```

The same kernel runs standalone. `model/java/RunExperiments.java` is a command-line runner, and `model/java/CoreTests.java` holds the tests.

## 2. How AnyLogic drives the kernel

The `PickingEngine` keeps its own future-event list, measured in seconds from its start. AnyLogic owns the clock:

1. `resetSimulation()` builds a `SimConfig`, generates or loads the 500-item dataset, creates the engine and stores `engineT0 = time()`.
2. `scheduleNextEngineEvent()` creates exactly one `EngineTick` dynamic event at `engineT0 + engine.nextEventTime()`.
3. When the tick fires, `onEngineTick(gen)` processes all kernel events due at `time() − engineT0` and schedules the next tick. A tick whose `gen` differs from the current generation belongs to a run that was reset, and it is ignored.
4. `animationTick` copies the kernel state at the current time into the shapes: tote positions along the loop, order totes, arm angles from 2-link inverse kinematics, the mounted gripper's colour, the item being carried and the detection cone. All motion is interpolated within the kernel's current event intervals, so the animation shows only simulated events.

Batch experiments (Exp 3 and 4) call `runPairedReplications(...)`. That runs the kernel to completion without the AnyLogic clock, which is fast, and writes CSV files.

## 3. Process logic (Figure 2)

**SKU totes (left column).** An order tote reaching its position adds its order lines to the request queue, which forms the SKU sequence. While fewer than `maxTotesInbound` totes are in the inbound part of the loop, the AS/RS releases the tote for the next request; consecutive requests for the same SKU share one tote. A released tote travels to the accumulation point and waits in FIFO order. It is indexed into the picking position when that position is free, and it stays there until the robot has grasped its last item. It then clears the position and returns to the AS/RS input. No tote can leave while a pick needs it: release happens only after the grasp of the tote's last line.

**Robot (centre column, `RobotState`).**
`IDLE → CHECKING_COMPATIBILITY → SELECTING_GRIPPER → [MOVING_TO_TES → EXCHANGING_GRIPPER → RETURNING_FROM_TES] → (WAITING_FOR_SKU_TOTE) → DETECTING (→ retry) → SELECTING_PICK_POINT → PICKING → TRANSFERRING → PLACING → RETURNING_TO_IDLE → IDLE`.
A gripper exchange is performed, and counted, only when the selected gripper differs from the mounted one. Because the next request is known as soon as its tote has been released, the exchange can overlap with the tote's travel. One robot executes all phases strictly in sequence. The tests confirm this: robot state times sum to the run length.

**Order totes (right column).** An empty tote travels to position 1, 2 or 3 and receives an order. When the order's last item is placed, the order is complete; the tote leaves and a new empty tote is sent to that position. Three orders are prepared at the same time.

## 4. Strategies (Section 3.4)

* `selectMinimumDetectionTimeGripper(item)`: the compatible gripper with the smallest assigned detection time. Exchanges are ignored.
* `selectMinimumExchangeGripper(item)`: keep the mounted gripper if it is compatible; otherwise use the compatible gripper with the smallest detection time. The optional look-ahead variant instead picks the compatible gripper that also serves the longest run of the next `lookaheadHorizon` requests.

Both strategies get identical datasets, order streams and settings for a given seed.

## 5. Mapping of the requested components

| Requested | Implementation |
|---|---|
| AS/RS | `PickingEngine.dispatchTotes()`: instant availability (paper assumption), returns counted in `totesReturned`; AS/RS in/out blocks in the animation |
| SKU conveyor loop | tote movement segments (`SKUTote.seg*`), accumulation, indexing, clearing, return; drawn as the loop of Figure 1 |
| Order tote conveyor | `OrderTote` positions, infeed, completion, replacement |
| UR5e manipulator | `RobotArm` + `RobotState` machine in `PickingEngine`; generic 2-link arm in 2D/3D |
| Multi-gripper TES | `ToolExchangeSystem` (mounted gripper, exchange count and time, mounted time per gripper); rack with three grippers |
| Pickit M-HD2 vision | `VisionSystem` (dataset detection times, optional retries); camera and detection cone |
| Synthetic dataset | `DatasetGenerator` (Java) = `scripts/generate_dataset.py` (Python), byte-identical output |
| Statistics | `StatisticsManager`, `RunResult`, `PickRecord`; `exportSimulationResults()` |
