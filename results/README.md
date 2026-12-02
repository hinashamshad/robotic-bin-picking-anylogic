# AnyLogic experiment results

The current `anylogic_strategy_comparison.csv` was produced by running the paired finite experiment in the native AnyLogic model. It contains 20 paired seeds (2025–2044), 600 pick requests and 60 assumed ten-item orders per replication and strategy.

`anylogic_strategy_comparison_summary.md` reports means and sample standard deviations by strategy, documents input assumptions and scope limits, and embeds the four-metric SVG comparison chart. Rebuild the summary/chart from the raw CSV with:

```powershell
python results/summarize_anylogic_experiment.py
```

The AnyLogic Main startup action overwrites the CSV when the experiment starts. Results are outputs from this student model under the stated assumptions, not the paper's published results. The paper's table is summarized separately in the root README and project report.
