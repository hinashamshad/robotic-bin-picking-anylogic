from __future__ import annotations

import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "results" / "anylogic_strategy_comparison.csv"
REPORT_PATH = ROOT / "results" / "anylogic_strategy_comparison_summary.md"
CHART_PATH = ROOT / "results" / "strategy_comparison.svg"

with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
    raw = list(csv.reader(f))
headers = raw[0]
rows = [dict(zip(headers, row)) for row in raw[1:] if row and row[0].isdigit()]
strategies = ["A_最小检测时间", "B_最小夹爪更换"]
assert len(rows) == 40, f"Expected 40 replication-strategy rows, found {len(rows)}"

metrics = [
    ("夹爪更换次数", "夹爪更换", "count"),
    ("平均拣取周期（秒/件）", "平均拣取周期秒", "seconds"),
    ("成功拣取吞吐量（件/小时）", "成功拣取件每小时", "rate"),
    ("机器人利用率", "机器人利用率", "percent"),
    ("平均等待时间（秒/件）", "平均等待秒", "seconds"),
    ("平均检测时间（秒/件，含重试）", "平均检测秒", "seconds"),
    ("平均订单完成时间（秒/单）", "平均订单完成秒", "seconds"),
    ("系统总完工时间（秒）", "系统总完工秒", "seconds"),
    ("完全履约订单数（每次60单）", "完全履约订单", "count"),
    ("成功拣取件数（每次600件）", "成功拣取", "count"),
    ("失败拣取件数（每次600件）", "失败拣取", "count"),
]

def values(strategy: str, column: str) -> list[float]:
    return [float(r[column]) for r in rows if r["策略"] == strategy]

def fmt(strategy: str, column: str, kind: str) -> str:
    v = values(strategy, column)
    mean = statistics.mean(v)
    sd = statistics.stdev(v)
    if kind == "percent":
        return f"{mean * 100:.2f}% ± {sd * 100:.2f}%"
    return f"{mean:.2f} ± {sd:.2f}"

def rel_change(column: str) -> str:
    a = statistics.mean(values(strategies[0], column))
    b = statistics.mean(values(strategies[1], column))
    if a == 0:
        return "—"
    return f"{(b - a) / a * 100:+.2f}%"

lines = [
    "# AnyLogic 配对策略实验结果",
    "",
    "结果直接来自 AnyLogic Main 的启动代码运行，并保存在 `results/anylogic_strategy_comparison.csv`。每个随机种子下，两策略共享SKU序列、料箱占用、夹爪兼容性和抓取随机数；共20个配对重复，每次600件SKU、60个订单。下表为20次重复的均值 ± 样本标准差。",
    "",
    "| 指标 | A：最小检测时间 | B：最小夹爪更换 | B相对A |",
    "|---|---:|---:|---:|",
]
for label, col, kind in metrics:
    lines.append(f"| {label} | {fmt(strategies[0], col, kind)} | {fmt(strategies[1], col, kind)} | {rel_change(col)} |")

lines += [
    "",
    "## 解读",
    "",
    f"在这组学生设定下，策略B的夹爪更换次数均值由 {statistics.mean(values(strategies[0], '夹爪更换')):.1f} 降到 {statistics.mean(values(strategies[1], '夹爪更换')):.1f}（约减少 {abs(float(rel_change('夹爪更换').strip('%+'))):.1f}%）。B选择保留当前可用夹爪，因此检测时间较长；但更少的10秒工具交换使平均拣取周期、排队等待和订单完成时间下降。",
    "",
    "策略A/B的完全履约订单数受本模型假设的抓取成功率影响。每件SKU最多尝试两次；两次失败的SKU计为失败，所属订单仍算已处理，但不计入完全履约订单。",
    "",
    "## 模型范围与假设",
    "",
    "- 论文给出的工具交换10秒、抓取与转移8秒、返回空闲2.5秒用于模型；检测均值按论文图4近似读取。",
    "- 论文没有完整公布检测/抓取原始数据，因此每个检测模式×夹爪的成功率是学生假设；检测均值的正负10%扰动、三种占用等级的等概率抽样和夹爪兼容集合分布也都是学生设定。",
    "- SKU到达采用平均20秒的指数间隔（0.05件/秒），输入输送时间5秒、每单10件、失败后最多重试一次，均为学生设定。论文支持三处订单料箱位置；模型用三个可复用位置来约束订单放入与释放。",
    "- 模型聚焦一个拣选工位，未模拟AS/RS内部逻辑。AnyLogic画布上的Source—Delay—Queue—Delay—Sink是系统示意/基础流程；两策略实验由Main的Java离散事件逻辑计算，不能把画布上的基础流当成策略统计来源。",
    "- 这些学生模型结果不应与论文表1的数值混称或强行校准一致。它们只说明在上述假设和启发式规则下的对照结果。",
    "",
    "## 运行方法",
    "",
    "在 AnyLogic 8.9.10 打开 `anylogic-model/RoboticBinPicking/RoboticBinPicking.alp`，按 F7 构建，再按 F5 打开仿真并点击播放。Main 启动时会运行20次配对实验，并覆盖生成CSV；连续运行可用于展示画布流程，完成后请停止该持续到达的示意流程。",
    "",
    "![两策略指标比较](strategy_comparison.svg)",
]
REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

panels = [
    ("夹爪更换次数", "夹爪更换", "次"),
    ("平均拣取周期", "平均拣取周期秒", "秒/件"),
    ("成功拣取吞吐量", "成功拣取件每小时", "件/小时"),
    ("平均订单完成时间", "平均订单完成秒", "秒/单"),
]
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760">',
    '<rect width="1200" height="760" fill="#ffffff"/>',
    '<text x="600" y="42" text-anchor="middle" font-family="Microsoft YaHei, sans-serif" font-size="25" font-weight="bold">AnyLogic 配对策略实验（20次重复；均值±样本标准差）</text>',
]
colors = ["#3978A8", "#D17B32"]
for index, (title, column, unit) in enumerate(panels):
    col, row = index % 2, index // 2
    x0, y0 = 60 + col * 580, 78 + row * 335
    chart_x, chart_y, chart_w, chart_h = x0 + 55, y0 + 54, 450, 220
    means = [statistics.mean(values(s, column)) for s in strategies]
    sds = [statistics.stdev(values(s, column)) for s in strategies]
    ymax = max(m + sd for m, sd in zip(means, sds)) * 1.18
    svg.append(f'<text x="{x0 + 280}" y="{y0 + 28}" text-anchor="middle" font-family="Microsoft YaHei, sans-serif" font-size="20" font-weight="bold">{title}（{unit}）</text>')
    svg.append(f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#555"/>')
    svg.append(f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#555"/>')
    for tick in range(5):
        value = ymax * tick / 4
        yy = chart_y + chart_h - chart_h * tick / 4
        svg.append(f'<line x1="{chart_x}" y1="{yy:.1f}" x2="{chart_x + chart_w}" y2="{yy:.1f}" stroke="#d9dee3"/>')
        svg.append(f'<text x="{chart_x - 9}" y="{yy + 5:.1f}" text-anchor="end" font-family="Arial,sans-serif" font-size="12">{value:.0f}</text>')
    for j, (mean, sd) in enumerate(zip(means, sds)):
        bx = chart_x + 95 + j * 205
        bw = 88
        bar_h = chart_h * mean / ymax
        by = chart_y + chart_h - bar_h
        svg.append(f'<rect x="{bx}" y="{by:.1f}" width="{bw}" height="{bar_h:.1f}" fill="{colors[j]}"/>')
        cap_y1 = chart_y + chart_h - chart_h * (mean + sd) / ymax
        cap_y2 = chart_y + chart_h - chart_h * max(0, mean - sd) / ymax
        cx = bx + bw / 2
        svg.append(f'<line x1="{cx}" y1="{cap_y1:.1f}" x2="{cx}" y2="{cap_y2:.1f}" stroke="#202830" stroke-width="2"/><line x1="{cx - 9}" y1="{cap_y1:.1f}" x2="{cx + 9}" y2="{cap_y1:.1f}" stroke="#202830" stroke-width="2"/><line x1="{cx - 9}" y1="{cap_y2:.1f}" x2="{cx + 9}" y2="{cap_y2:.1f}" stroke="#202830" stroke-width="2"/>')
        svg.append(f'<text x="{cx}" y="{chart_y + chart_h + 23}" text-anchor="middle" font-family="Microsoft YaHei, sans-serif" font-size="14">{"A 最小检测时间" if j == 0 else "B 最小夹爪更换"}</text>')
        svg.append(f'<text x="{cx}" y="{by - 8:.1f}" text-anchor="middle" font-family="Arial,sans-serif" font-size="13">{mean:.1f} ± {sd:.1f}</text>')
svg.append("</svg>")
CHART_PATH.write_text("\n".join(svg), encoding="utf-8")

print(f"Wrote {REPORT_PATH}")
print(f"Wrote {CHART_PATH}")
