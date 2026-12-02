# Paper verification and AnyLogic model — Stage 1

## Source checked

Jakob Marolt, Primož Bencak, Suhaib Mambayil, and Tone Lerher, “Robotic Bin Picking with Adaptive Detection Time and Multi-Gripper Coordination,” *IFAC-PapersOnLine* 59(10), 1998–2003 (2025), DOI: 10.1016/j.ifacol.2025.09.336. The six-page PDF supplied in this project folder was extracted and read page by page.

## Professor-requirement fit

- **Recent:** 2025 publication.
- **Simulation/AnyLogic relevance:** directly satisfied. Section 3.3 says the order-picking simulation was developed in AnyLogic; section 4.2 reports simulation experiments.
- **Defined, feasible scope:** compares two gripper selection policies for conveyor-fed robotic picking, informed by laboratory detection measurements.
- **Important caveat:** this paper is not a general warehouse or AS/RS simulation. In its model, SKU totes are assumed always available, so the AS/RS itself is outside the simulated bottleneck. The paper is appropriate for the course and feasible as a focused AnyLogic replication/learning project.

## What the authors actually studied

The physical process has a stationary Pickit M-HD2 3D vision system, a UR5e manipulator, and three interchangeable grippers: Soft Robotics mGrip P2 flexible two-finger, Robotiq FT-85 parallel two-finger, and Robotiq EPick vacuum. The paper describes SKU totes on a conveyor loop and separate order totes moving through three positions so multiple orders can be prepared. The camera selects pickable items; gripper compatibility constrains the selection. When the mounted gripper is unsuitable, the arm travels to a tool exchange system (TES), exchanges tools, and returns before picking.

The laboratory measurements varied gripper, detection setting (fast/normal/slow), and tote occupancy (1/3, 2/3, 3/3). The authors describe 10 series × 5 repetitions, i.e. 50 detection tests per gripper and occupancy level; they also state detection settings were tested. Synthetic data comprised 500 virtual items with compatibility assigned to one, two, or all three grippers; compatibility was uniformly distributed. Detection times and success rates used normal distributions parameterized from laboratory means and standard deviations.

The AnyLogic model compared:

1. **Minimal detection time:** choose the compatible gripper/detection setting with the shortest detection time, accepting more exchanges.
2. **Minimal gripper exchanges:** favor fewer tool changes, accepting slightly longer detection time.

The authors set tool exchange to 10 s, item pick and transfer to 8 s, and post-processing/return-to-idle to 2.5 s. Detection times were derived from their laboratory results. They report average cycle times of 39.31 s and 38.17 s, throughput of 94.3 and 91.6 orders/hour, 1,320 and 970 exchanges, and average detection times of 3.91 and 4.29 s for the minimal-detection and minimal-exchange strategies, respectively. Their discussion says exchanges fell 26.5%; cycle-time difference was about 2.9%. The paper’s wording is internally ambiguous about whether the 2.9% cycle-time “improvement” refers to the direction shown by Table 1; Table 1 itself shows 38.17 s is lower than 39.31 s, while 94.3 orders/hour is higher than 91.6. We should report the table values verbatim and flag this inconsistency rather than silently reconcile it.

## Limits and distinctions

- The paper gives the setup and summary metrics but does not publish the complete 500-item dataset or all empirical mean/standard-deviation values in retrievable tabular form. We must not claim exact data replication until those values are transcribed from figures/tables or acquired from authors.
- The reported throughput row is labeled “Orders per hour,” although the prose describes per-item cycle time; preserve the paper’s label and avoid assuming a denominator beyond what is stated.
- No replication run has been executed yet. The published metrics above are **authors’ results**, not our simulation results.
- Our course model will be a **student implementation inspired by the paper**, not a claim to reproduce the authors’ exact AnyLogic project.

## Stage 1 implementation specification

Keep the first model focused on the station, as the paper does. Do not model warehouse rack geometry, SKU generation from an operating AS/RS, or detailed robot kinematics in this first stage.

### First process flow

```text
SKU arrival (AS/RS assumed available)
  → SKU queue / conveyor to pick station
  → Check current gripper compatibility
      → if unsuitable: TES exchange (10 s) and return to idle
  → Detection delay (empirical input, to be transcribed)
  → pick success/failure (probability input, to be transcribed)
  → successful pick/transfer (8 s) and post-process/return (2.5 s)
  → assign item to one of three order-tote positions
  → completed order tote exits; SKU tote returns
```

### Stage 1 build order in AnyLogic

1. Create a **Discrete Event** model. Set model time units to seconds.
2. Create a `SKU` agent with fields for item ID, compatible grippers, selected detection mode, detection-time mean/deviation, and pick-success probability. For the first structural build, use three static sample items; mark their values “placeholder” and replace them before quantitative runs.
3. In `Main`, make a process flow using `Source → Queue → Delay (conveyor travel) → Seize (robot) → SelectOutput (gripper compatible?)`. The incompatible branch goes through a 10-second TES delay and rejoins before detection. Compatible items bypass the TES delay.
4. Add the detection delay, a probabilistic success/failure split, an 8-second pick/transfer delay on success, and a 2.5-second return/post-process delay. Failed picks should be counted and then routed to a clearly specified retry or reject rule; this rule is not detailed sufficiently in the paper, so it must be labeled as a student assumption.
5. Release the robot after the cycle. Add counters for picks, failures, exchanges, and completed orders. Model three order-tote positions as a simple order accumulation state before adding conveyor animation.
6. Only after the structure works, implement the two strategy policies and feed in empirical detection distributions. Run replications and label all resulting estimates as student-model results.

### Data currently verified from article

| Input/measure | Value stated in paper | Use/status |
|---|---:|---|
| Robot | UR5e | System description |
| Vision system | Pickit M-HD2 | System description |
| Grippers | mGrip P2 soft; Robotiq FT-85 two-finger; Robotiq EPick vacuum | System description |
| Detection settings | Fast, normal, slow | Laboratory/model factor |
| Tote occupancy | 1/3, 2/3, 3/3 | Laboratory factor |
| Virtual items | 500 | Synthetic data |
| Tool exchange | 10 s | Simulation input |
| Pick/transfer | 8 s | Simulation input |
| Post-process/return idle | 2.5 s | Simulation input |
| Empirical detection means/SDs | Shown graphically; exact full table not stated in article text | Must transcribe/approximate explicitly or use student assumptions |
| SKU supply | Always available | AS/RS excluded from modeled bottleneck |

## Roadmap

1. **Paper verification (complete):** record scope, method, inputs, results, limitations, and the table/prose inconsistency.
2. **Structural model (current stage):** build the single-robot station process and verify entity routing/counters using temporary placeholders.
3. **Data transcription:** extract figure values and uncertainty from the paper; mark chart-read values as approximate. Keep any unavailable values as explicit student assumptions.
4. **Policy logic:** implement both selection strategies over the same SKU sequence and random-number conditions where possible.
5. **Experiments:** set warm-up/horizon/replication design; capture cycle time, throughput, exchanges, success/failure, waiting and utilization.
6. **Validation and interpretation:** compare trends and published summary metrics, explain differences, never pass student outputs off as published results.
7. **Report, translation, and presentation:** prepare after model and results are stable.

## Software/setup

AnyLogic 8.9 Personal Learning Edition is installed on this machine. The model should be saved as an AnyLogic project folder (`.alp` plus generated project files). Start with a Process Modeling Library flowchart and standard Java agent variables; detailed animation is optional until the process logic and data are validated. No model file or simulation run has been created or tested yet.
