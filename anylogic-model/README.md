# AnyLogic station model

This project follows the 2025 paper’s station-level scope: SKU totes are assumed available from the AS/RS; the modeled work is the conveyor-fed robotic picking station and its separate order-tote flow.

## Verified paper inputs

- TES/tool exchange: 10 s
- Pick and transfer: 8 s
- Post-process/return to idle: 2.5 s
- Three grippers and fast/normal/slow detection modes
- Empirical detection-time and success-rate distributions are needed before quantitative comparison.

Do not present any values marked `PLACEHOLDER` as paper data. No simulation results are present yet.

## Build status

The model is an AnyLogic 8.9.10 project. The `.alp` format is an application-generated XML model with version-specific serialization. Main's startup Java code runs the paired finite experiment and writes the strategy comparison CSV under the repository's `results/` directory. The visible Process Modeling flow is illustrative and does not generate those comparison metrics.

## Stage 1 flow

SKU source → conveyor-to-station delay → robot resource → check gripper compatibility → optional TES delay → camera detection → success/failure → successful pick/transfer → return/post-process → release robot → order tote completion tracking.

Failure handling and conveyor travel time are not specified completely in the paper; they must remain explicit student assumptions.
