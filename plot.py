"""Plot test metrics by demand regime and queue from the recorded results."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


RESULTS = Path(__file__).parent / "results"
data = json.loads((RESULTS / "results.json").read_text())
figure, axes = plt.subplots(2, 2, figsize=(10, 6.6), sharex=True, layout="constrained")
figure.suptitle("Help desk staffing under regular and peak demand", fontsize=15)
for column, (suffix, label) in enumerate((
    ("breach_pct", "SLA breaches (%)"), ("open", "Open tickets at closing (mean)")
)):
    for row, queue in enumerate(("urgent", "routine")):
        ax = axes[row, column]
        key = f"{queue}_{suffix}"
        for offset, method, name, color in (
            (-0.17, "baseline", "Threshold rule", "#315a7d"),
            (0.17, "q_learning", "Q-learning", "#be6036"),
        ):
            bars = ax.bar(
                [x + offset for x in (0, 1)],
                [data["test"][kind][method][key] for kind in ("regular", "peak")],
                0.32, label=name, color=color,
            )
            ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
        ax.set_title(f"{queue.title()} · {label}", fontsize=11)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.15)
        ax.set_xticks((0, 1), ("Regular", "Peak"))
        ax.grid(axis="y", alpha=0.18)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
axes[0, 1].legend(frameon=False, fontsize=9, loc="upper left")
figure.savefig(RESULTS / "queue_metrics.png", dpi=160)
