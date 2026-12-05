#!/usr/bin/env python3
"""
Statistical analysis of the replication and sensitivity outputs of the robotic bin-picking
model, and comparison with Table 1 of Marolt et al. (2025).

Inputs  (written by `java RunExperiments replicate|sensitivity|picklog`, or exported by the
         AnyLogic model's "Comparative" experiment):
    <dir>/strategy1_results.csv, <dir>/strategy2_results.csv, <dir>/sensitivity_results.csv
Outputs:
    <out>/comparative_results.csv   per-metric mean, SD, 95% CI per strategy + Table 1 values
    <out>/paired_differences.csv    paired (same seed) strategy-2 minus strategy-1 differences
    <out>/figures/*.png             figures (when --figures is given)

Usage:
    python analyze_results.py --in ../results --out ../results --figures

The published values are kept exactly as printed in Table 1; they are never used as model inputs.
"""
import argparse
import math
import os

import numpy as np
import pandas as pd
from scipy import stats

# Table 1 of the paper, preserved exactly (column order: minimal detection time, minimal exchanges)
PAPER = {
    "avg_item_cycle_time_s": (39.31, 38.17),
    "orders_per_hour": (94.3, 91.6),
    "gripper_exchanges": (1320, 970),
    "avg_detection_time_s": (3.91, 4.29),
}
PAPER_TEXT = {"exchange_reduction_pct": 26.5, "cycle_time_reduction_pct": 2.9}

METRICS = [
    ("avg_item_cycle_time_s", "Average item cycle time (makespan / items picked)", "s"),
    ("avg_robot_cycle_time_s", "Average robot cycle per item", "s"),
    ("orders_per_hour", "Completed orders per hour", "1/h"),
    ("items_per_hour", "Picked items per hour", "1/h"),
    ("gripper_exchanges", "Number of gripper exchanges", "count"),
    ("exchanges_per_pick", "Gripper exchanges per picked item", "-"),
    ("avg_detection_time_s", "Average detection time", "s"),
    ("total_exchange_time_s", "Total gripper exchange time", "s"),
    ("makespan_s", "Order preparation makespan", "s"),
    ("robot_utilization", "Robot utilisation", "-"),
    ("tote_wait_time_s", "Robot waiting for SKU tote (total)", "s"),
    ("avg_order_flow_time_s", "Average order flow time", "s"),
]


def ci(x):
    x = np.asarray(x, float)
    n = len(x)
    m, sd = x.mean(), x.std(ddof=1)
    h = stats.t.ppf(0.975, n - 1) * sd / math.sqrt(n)
    return m, sd, m - h, m + h, n


def comparative(s1, s2):
    rows = []
    for key, label, unit in METRICS:
        for k, (name, df) in enumerate((("MIN_DETECTION_TIME", s1), ("MIN_GRIPPER_EXCHANGES", s2))):
            m, sd, lo, hi, n = ci(df[key])
            pv = PAPER.get(key, (None, None))[k]
            rows.append(dict(metric=key, description=label, unit=unit, strategy=name, n_reps=n, mean=m, sd=sd,
                             ci95_low=lo, ci95_high=hi, paper_table1=pv,
                             abs_diff_vs_paper=(m - pv) if pv is not None else None,
                             pct_diff_vs_paper=(100 * (m - pv) / pv) if pv is not None else None))
    # the paper's "orders per hour" row equals 3600 / cycle time of the OTHER column; compare items/h to it too
    for k, name in enumerate(("MIN_DETECTION_TIME", "MIN_GRIPPER_EXCHANGES")):
        df = (s1, s2)[k]
        m, sd, lo, hi, n = ci(df["items_per_hour"])
        pv = PAPER["orders_per_hour"][k]
        rows.append(dict(metric="items_per_hour_vs_paper_orders_per_hour",
                         description="Picked items per hour compared with the paper's 'orders per hour' row (see Validation_Report)",
                         unit="1/h", strategy=name, n_reps=n, mean=m, sd=sd, ci95_low=lo, ci95_high=hi, paper_table1=pv,
                         abs_diff_vs_paper=m - pv, pct_diff_vs_paper=100 * (m - pv) / pv))
    return pd.DataFrame(rows)


def paired(s1, s2):
    rows = []
    for key, label, unit in METRICS:
        d = s2[key].values - s1[key].values
        m, sd, lo, hi, n = ci(d)
        rel = 100 * (s1[key].values - s2[key].values) / s1[key].values
        rm, rsd, rlo, rhi, _ = ci(rel)
        t = stats.ttest_rel(s2[key].values, s1[key].values)
        rows.append(dict(metric=key, unit=unit, n_pairs=n, mean_diff_s2_minus_s1=m, sd_diff=sd, ci95_low=lo, ci95_high=hi,
                         mean_reduction_pct_s2_vs_s1=rm, reduction_ci95_low=rlo, reduction_ci95_high=rhi,
                         paired_t_p_value=t.pvalue))
    out = pd.DataFrame(rows)
    out["paper_reduction_pct"] = out.metric.map({"gripper_exchanges": PAPER_TEXT["exchange_reduction_pct"],
                                                 "avg_item_cycle_time_s": PAPER_TEXT["cycle_time_reduction_pct"]})
    return out


# ---------------------------------------------------------------- figures (plain matplotlib)
C1, C2, PAPERC = "#1f6fb4", "#d9622b", "#222222"


def fig_comparison(s1, s2, plt):
    keys = [("avg_item_cycle_time_s", "Item cycle time (s)"), ("items_per_hour", "Items per hour"),
            ("exchanges_per_pick", "Gripper exchanges per pick"), ("avg_detection_time_s", "Detection time (s)")]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.6))
    rng = np.random.default_rng(0)
    for ax, (key, lab) in zip(axes, keys):
        for k, (df, col) in enumerate(((s1, C1), (s2, C2))):
            y = df[key].values
            ax.scatter(k + rng.uniform(-0.12, 0.12, len(y)), y, s=8, color=col, alpha=0.45, linewidths=0)
            m, sd, lo, hi, n = ci(y)
            ax.errorbar(k + 0.28, m, yerr=[[m - lo], [hi - m]], fmt="o", color=col, ms=4, capsize=2, lw=1)
        pk = {"avg_item_cycle_time_s": PAPER["avg_item_cycle_time_s"], "items_per_hour": PAPER["orders_per_hour"],
              "avg_detection_time_s": PAPER["avg_detection_time_s"]}.get(key)
        if pk:
            ax.scatter([0.28, 1.28], pk, marker="D", s=18, facecolors="none", edgecolors=PAPERC, linewidths=0.9, zorder=5)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["Min.\ndetection", "Min.\nexchanges"])
        ax.set_ylabel(lab)
        ax.set_xlim(-0.45, 1.6)
        ax.margins(y=0.12)
    h = axes[0].scatter([], [], marker="D", s=18, facecolors="none", edgecolors=PAPERC)
    e = axes[0].errorbar([], [], yerr=[], fmt="o", color="#666666", ms=4, capsize=2, lw=1)
    d = axes[0].scatter([], [], s=8, color="#666666", alpha=0.45, linewidths=0)
    fig.legend([d, e, h], ["One replication", "Mean and 95% CI (30 paired runs)", "Paper, Table 1"],
               loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(w_pad=1.2, rect=(0, 0, 1, 0.9))
    return fig


def fig_sensitivity(sens, plt):
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6))
    panels = [("gripper_exchange_time_s", "Gripper exchange time (s)", None, "Exchange time drives the gap"),
              ("detection_time_scale", "Detection time scale factor", None, "Detection speed shifts both"),
              ("supply_constrained_whatif(exploratory)", "SKU conveyor speed (m/s)", "K=1,v=", "What-if: one tote at a time")]
    for ax, (fac, xl, strip, title) in zip(axes, panels):
        ax.set_title(title)
        sub = sens[sens.factor == fac]
        for strat, col, lab in (("MIN_DETECTION_TIME", C1, "Min. detection"), ("MIN_GRIPPER_EXCHANGES", C2, "Min. exchanges")):
            d = sub[sub.strategy == strat].copy()
            x = d.level.str.replace(strip, "", regex=False).astype(float) if strip else d.level.astype(float)
            ax.errorbar(x, d.avg_item_cycle_time_s, yerr=d.ci95, color=col, marker="o", ms=3, lw=1.2, capsize=2, label=lab)
        ax.set_xlabel(xl)
        ax.set_ylabel("Item cycle time (s)")
        ax.margins(0.06)
    axes[0].axvline(10, color="#999999", lw=0.8, ls=":", zorder=0)
    axes[1].axvline(1.0, color="#999999", lw=0.8, ls=":", zorder=0)
    axes[0].legend(loc="upper left")
    fig.tight_layout(w_pad=1.2)
    return fig


def fig_lab_parameters(plt, params_csv):
    p = pd.read_csv(params_csv)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6))
    modes = ["FAST", "NORMAL", "SLOW"]
    cols = {"FAST": "#4a86c8", "NORMAL": "#f39248", "SLOW": "#9a9a9a"}
    grips = ["2F", "SG", "VAC"]
    for ax, (mcol, scol, yl) in zip(axes, (("count_mean", "count_sd", "Successful detections (count)"),
                                           ("time_mean_s", "time_sd_s", "Detection time (s)"))):
        for j, m in enumerate(modes):
            d = p[p["mode"] == m].set_index("gripper").loc[grips]
            x = np.arange(3) + (j - 1) * 0.26
            ax.bar(x, d[mcol], width=0.24, color=cols[m], label=m.capitalize())
            ax.errorbar(x, d[mcol], yerr=d[scol], fmt="none", ecolor="#444444", lw=0.8, capsize=2)
        ax.set_xticks(range(3))
        ax.set_xticklabels(["2F", "SG", "Vacuum"])
        ax.set_ylabel(yl)
    fig.legend(*axes[1].get_legend_handles_labels(), loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0),
               handlelength=1, columnspacing=0.8, title=None)
    fig.tight_layout(w_pad=1.5, rect=(0, 0, 1, 0.9))
    return fig


def main(indir, outdir, figures=False, params_csv=None, style=None, keep_open=False):
    s1 = pd.read_csv(os.path.join(indir, "strategy1_results.csv"))
    s2 = pd.read_csv(os.path.join(indir, "strategy2_results.csv"))
    assert (s1.seed.values == s2.seed.values).all(), "replications must be paired by seed"
    assert s1.completed.all() and s2.completed.all(), "every replication must complete all orders"
    comp, pair = comparative(s1, s2), paired(s1, s2)
    os.makedirs(outdir, exist_ok=True)
    comp.to_csv(os.path.join(outdir, "comparative_results.csv"), index=False, float_format="%.4f")
    pair.to_csv(os.path.join(outdir, "paired_differences.csv"), index=False, float_format="%.6g")
    figs = {}
    if figures:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        if style:
            style()
        figs["strategy_comparison_vs_table1.png"] = fig_comparison(s1, s2, plt)
        sp = os.path.join(indir, "sensitivity_results.csv")
        if os.path.exists(sp):
            figs["sensitivity_cycle_time.png"] = fig_sensitivity(pd.read_csv(sp), plt)
        if params_csv and os.path.exists(params_csv):
            figs["laboratory_parameters_fig3_fig4.png"] = fig_lab_parameters(plt, params_csv)
        os.makedirs(os.path.join(outdir, "figures"), exist_ok=True)
        for name, f in figs.items():
            f.savefig(os.path.join(outdir, "figures", name))
        if not keep_open:
            for f in figs.values():
                plt.close(f)
    return comp, pair, figs


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="indir", default="../results")
    ap.add_argument("--out", default="../results")
    ap.add_argument("--params", default="../data/detection_parameters.csv")
    ap.add_argument("--figures", action="store_true")
    a = ap.parse_args()
    comp, pair, _ = main(a.indir, a.out, a.figures, a.params)
    print(comp.to_string(index=False))
    print(pair.to_string(index=False))
