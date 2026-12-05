# Robotic bin picking with adaptive detection and multi-gripper coordination

Course project based on Jakob Marolt, Primož Bencak, Suhaib Mambayil and Tone Lerher (2025), “Robotic Bin Picking with Adaptive Detection Time and Multi-Gripper Coordination,” *IFAC-PapersOnLine* 59(10), 1998–2003. DOI: 10.1016/j.ifacol.2025.09.336.

## Reproducible simulation reconstruction

The [reconstruction](reconstruction/README.md) includes the AnyLogic model, a standalone Java event engine, a 500-item synthetic dataset, and results from 30 paired replications. Start with the [run guide](reconstruction/documentation/User_Guide.md) or the [validation report](reconstruction/documentation/Validation_Report.md). The reconstruction's published CSVs come from its standalone kernel. Native AnyLogic execution of the reconstruction remains unverified.

## Earlier implementation

- `research-paper/README.md` — paper citation and source attribution. The publisher PDF is not included.
- `anylogic-model/RoboticBinPicking/RoboticBinPicking.alp` — native AnyLogic 8.9.10 model. Main's startup Java code runs a finite paired discrete-event comparison of two gripper policies and writes 20 replications per policy to CSV. Each replication has 600 SKU picks, 60 ten-item orders and three reusable tote positions. The visible Source → Delay → Queue → Delay → Sink Process Modeling flow remains an architecture/smoke-flow illustration; it does not generate the paired strategy metrics.
- `documentation/beginner_glossary.md` — plain-language definitions of the paper's robotics and simulation concepts.
- Full-text Chinese translations are excluded from this public repository. They are course deliverables; check copyright and course rules before redistributing them.
- `documentation/project_report_draft.md` — research and implementation report draft.
- `simulation-data/model_parameters.csv` — source status for model values; unreported inputs are marked unavailable or assumptions.
- PowerPoint files and presentation materials are excluded from this repository.
- `results/anylogic_strategy_comparison.csv` — 40 replication rows produced by the AnyLogic startup experiment, with a Chinese summary.
- `results/anylogic_strategy_comparison_summary.md` and `results/strategy_comparison.svg` — Chinese results, assumptions, interpretation and mean ± sample-SD charts.
- `results/summarize_anylogic_experiment.py` — rebuilds the report and SVG from the AnyLogic CSV.
- `results/README.md` — experiment provenance and result-file guide.
- `figures/README.md` — instructions for adding genuine AnyLogic screenshots and charts after runs.
- `.gitignore` — excludes generated files and local build intermediates.

## Research scope

The paper models a robotic picking station and assumes SKU totes are available from the AS/RS. It compares a minimum detection-time policy with a minimum gripper-exchange policy. The AnyLogic startup experiment implements heuristic versions of both policies, limited retries, three reusable tote positions and order-completion measures. Inputs absent from the paper are explicitly treated as student assumptions. This is a student discrete-event model inspired by the paper, not an exact replication of the authors' unpublished input data or their full model.

## What the paper reports

The simulation uses 10 s for tool exchange, 8 s for pick and transfer, and 2.5 s for post-processing/return to idle. Detection distributions and success data come from laboratory measurements, but the complete underlying dataset is not published in the paper. The authors' Table 1 reports cycle times of 39.31 s (minimum detection) and 38.17 s (minimum exchanges), order rates of 94.3 and 91.6 orders/hour, exchange counts of 1,320 and 970, and mean detection times of 3.91 s and 4.29 s. The discussion's claim about a 2.9% improvement is directionally ambiguous relative to Table 1. These are published author results, not results from this student model.

## Run the model

Open the `.alp` file in AnyLogic 8.9.10. Press F7 to build, F5 to open the experiment, then Play. Main's startup action runs the paired finite experiments and overwrites `results/anylogic_strategy_comparison.csv`; the visible block flow then continues as an unbounded process-flow illustration, so stop it after observing the flow. Read `results/anylogic_strategy_comparison_summary.md` before interpreting outputs. The model does not simulate AS/RS internals or use a fully tabulated empirical detection/success dataset.

## Academic integrity

This project is a student implementation inspired by the paper. Cite the authors for the article's setup and results. Label all added assumptions and all simulation outputs as student-model assumptions/results. The publisher's paper PDF is excluded; link to its DOI instead. Review course rules before publicly distributing the Chinese translation.

