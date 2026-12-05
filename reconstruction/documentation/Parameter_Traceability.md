# Parameter traceability

Source paper: J. Marolt, P. Bencak, S. Mambayil, T. Lerher, "Robotic Bin Picking with Adaptive Detection Time and Multi-Gripper Coordination", *IFAC-PapersOnLine* 59-10 (2025) 1998–2003, doi:10.1016/j.ifacol.2025.09.336.

Status key:

* **Reported**: the value is stated in the paper's text or tables.
* **Digitised**: the value was read from Figures 3 and 4. Both figures are vector drawings in the PDF, so their bar tops and error-bar ends were taken from the PDF drawing commands (`data/figure3_figure4_vector_digitized.csv`), not estimated by eye. The gridlines fit with a maximum residual of 0.007 units. Every value that the text also quotes matches it within 0.02 (for example 2F fast 3.244 s against the reported 3.25 s).
* **Assumed**: the paper does not give the value. It is a configurable assumption with the rationale given here and in `Assumptions_and_Limitations.md`.

All parameters live in one place in code: `SimConfig` and `DetectionParams` in `model/java/BinPickingCore.java`, which is also Main's *Additional class code* in AnyLogic. Copies are written to `data/detection_parameters.csv` and `data/simulation_parameters.csv`.

## 1. System structure

| Parameter | Value | Unit | Source | Status |
|---|---|---|---|---|
| Robotic manipulator | Universal Robots UR5e | – | Abstract; Sec. 3.1 | Reported |
| Gripper 1 | Two-finger (2F), Robotiq "FT-85", parallel configuration | – | Sec. 3.1 | Reported (the paper's spelling is kept) |
| Gripper 2 | Soft gripper (SG), Soft Robotics mGrip P2 | – | Sec. 3.1 | Reported |
| Gripper 3 | Vacuum (VAC), Robotiq EPick | – | Sec. 3.1 | Reported |
| Machine vision | Pickit M-HD2, stationary camera | – | Sec. 2; 3.1 | Reported |
| Number of gripper types | 3 | – | Sec. 3.1 | Reported |
| Detection modes | fast, normal, slow | – | Sec. 2; Fig. 3–4 | Reported |
| Occupancy levels | 1/3, 2/3, 3/3 | – | Sec. 3.1 | Reported |
| Lab repetitions | 10 series × 5 repetitions = 50 tests per gripper and occupancy level | – | Sec. 3.1 | Reported (documentation only) |
| Item types in the lab | 4 | – | Sec. 3.1 | Reported (documentation only) |
| Order tote positions | 3 | positions | Fig. 1, Fig. 2 | Reported (figures) |
| Strategies | Minimal detection time; minimal number of gripper exchanges | – | Sec. 3.4 | Reported |
| SKU tote availability | always available when needed | – | Sec. 3.3 | Reported |

## 2. Times (Section 4.2)

| Parameter | Value | Unit | Source | Status |
|---|---|---|---|---|
| `gripperExchangeTime` | 10 | s | Sec. 4.2 | Reported. Taken as the total exchange including the moves to and from the TES, so no move is counted twice |
| `pickTransferTime` | 8 | s | Sec. 4.2 ("grasping … and transferring") | Reported |
| `returnToIdleTime` | 2.5 | s | Sec. 4.2 | Reported |
| Split of the 10 s exchange (move to TES / swap / return) | 25 % / 50 % / 25 % | – | – | Assumed; changes only the animation and the state statistics, not the 10 s total |
| Split of the 8 s pick (grasp / transfer / place) | 25 % / 50 % / 25 % | – | – | Assumed. The grasp share also decides when the SKU tote may leave (see A8) |
| `selectPickPointTime`, `checkCompatibilityTime` | 0 | s | Fig. 2 shows the steps; no time is given | Assumed |

## 3. Detection statistics (Section 4.1, Figures 3 and 4)

Detection time (s): mean ± SD, where the SD is the half-length of the error bar.

| Gripper | Fast | Normal | Slow |
|---|---|---|---|
| 2F | **3.25** ± 0.70 | 4.05 ± 0.84 | **6.34** ± 1.26 |
| SG | **2.45** ± 0.32 | 3.02 ± 0.38 | **4.59** ± 0.48 |
| VAC | **3.72** ± 0.56 | 4.62 ± 0.64 | **7.21** ± 0.87 |

Successful detections (count): mean ± SD.

| Gripper | Fast | Normal | Slow |
|---|---|---|---|
| 2F | **2.6** ± 2.24 | 3.10 ± 2.32 | **3.4** ± 2.37 |
| SG | **4.2** ± 2.22 | 6.14 ± 2.18 | **8.0** ± 2.05 |
| VAC | **12.6** ± 7.08 | 12.87 ± 7.42 | **13.1** ± 7.54 |

Bold values are reported in the text of Sec. 4.1. All other values are digitised from Figures 3 and 4 (two decimals). The text says the vacuum SDs are "around 7.0 to 7.5"; the digitised values are 7.08–7.54.

| Parameter | Value | Unit | Source | Status |
|---|---|---|---|---|
| Detection-time distribution | Normal(mean, SD), re-drawn when below `minDetectionTime` | – | Sec. 3.2 | Reported (normal); the truncation is assumed |
| `minDetectionTime` | 0.1 | s | – | Assumed. It enforces physical validity and never bound in the shipped dataset, whose shortest time is 1.58 s |
| Success-rate distribution | Normal(p̄, σp), clamped to [0, 1] | – | Sec. 3.2 | Reported (normal); the clamping is assumed |
| Conversion of a count into a per-scan probability | p = count / `successDenominator` | – | – | **Assumed**. The paper gives counts, not probabilities, and does not say how many items were in a tote |
| `successDenominator` | 20 | items | – | Assumed: a full tote of 30 items, averaged over the 1/3, 2/3 and 3/3 levels. It must exceed about 21 for a full tote, the top of the vacuum error bar. Sensitivity covers 13.1, 20, 30 and 50, and a Poisson "at least one detection" model |
| Mode assignment | cascade: fast is accepted with probability p_fast, else normal with p_normal, else slow | – | Sec. 3.2 says only "determined probabilistically" | Assumed (documented sampling method) |
| `occupancyTimeFactor` (1/3, 2/3, 3/3) | 0.90, 1.00, 1.10 | × | Sec. 5 says denser totes take longer | Assumed; the mean is 1, so the pooled values above are preserved |
| `occupancyProbability` | 1/3 each | – | – | Assumed |

## 4. Synthetic dataset (Section 3.2)

| Parameter | Value | Source | Status |
|---|---|---|---|
| Number of virtual items | 500 | Sec. 3.2 | Reported |
| Compatibility categories | 1, 2 or 3 grippers, uniformly distributed | Sec. 3.2 | Reported. Implemented as exact quotas of 167/167/166, shuffled |
| Gripper combination within a category | uniform over the valid combinations | – | Assumed (documented) |
| Dataset seed shipped | 2026 | – | Choice |
| Item fields | id, SKU, compatible grippers, count, occupancy, mode, detection time and success rates per gripper | Sec. 3.2 | Reported fields plus extra columns |

## 5. Station logistics (not reported; all assumed and configurable)

| Parameter | Default | Unit | Rationale |
|---|---|---|---|
| `skuConveyorSpeed` | 0.5 | m/s | Typical tote conveyor |
| `inboundLength` / `returnLength` | 6 / 6 | m | Loop of Fig. 1 |
| `totePitch` | 0.8 | m | Tote length plus gap |
| `maxTotesInbound` | 3 | totes | Fig. 1 shows three totes around the station |
| `releaseToteAfterGrasp` | true | – | The tote can leave once the item has been lifted out |
| `orderConveyorSpeed` | 0.5 | m/s | – |
| `orderEntryDistance`, `orderSlotPitch` | 1.0, 0.8 | m | The empty tote moves to positions 1, 2, 3 (Fig. 2) |
| `orderExitTime` | 3 | s | Completed tote leaves its position |
| `numOrders` | 1000 | orders | Run length (the paper's is unreported); about 3000 picks |
| Order size | uniform 1–5 | items | Not reported; sensitivity uses 1–1, 3–8 and 5–10 |
| Order arrival | backlog at t = 0 | – | Makespan objective of Sec. 2; Poisson arrivals are optional |
| Initial gripper | AUTO (the strategy's choice for the first item; not counted as an exchange) | – | – |
| Replications | 30 paired (seeds 1–30); sensitivity 10 paired (seeds 1001–1010) | – | Choice |

## 6. Published benchmark (Table 1), never used as an input

| Metric | Minimal detection time | Minimal gripper exchanges |
|---|---|---|
| Avg. cycle time (s) | 39.31 | 38.17 |
| Orders per hour | 94.3 | 91.6 |
| Number of exchanges | 1320 | 970 |
| Avg. detection time (s) | 3.91 | 4.29 |

The text adds a reduction of about 26.5 % in exchanges and of 2.9 % in cycle time. `Validation_Report.md` §3 discusses an internal inconsistency in this table.
