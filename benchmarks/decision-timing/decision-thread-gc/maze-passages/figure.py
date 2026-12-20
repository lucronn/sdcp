"""Plot separately measured memory and CPU for the three pictured maze layouts."""

import json
from pathlib import Path

import matplotlib.pyplot as plt

out = Path(__file__).resolve().parent
data = json.loads((out / "qualification.json").read_bytes())["hosts"]
fig, panels = plt.subplots(1, 2, figsize=(10, 4.1))
fig.patch.set_facecolor("white")
for panel, metric, unit, divisor in zip(
    panels,
    ("retained_bytes", "isolated_cpu_ns"),
    ("Retained memory (KiB)", "Decision-thread CPU (ms)"),
    (1024, 1e6),
):
    for i, role in enumerate(("Installed at start", "Candidate")):
        positions = [n + (i - 0.5) * 0.34 for n in (0, 1)]
        vals = [data[h]["timings"][metric][i] / divisor for h in ("mac", "linux")]
        bars = panel.bar(
            positions, vals, width=0.32, color=("#657789", "#008466")[i], label=role
        )
        panel.bar_label(
            bars,
            labels=[
                f"{v:,.0f}" if metric == "retained_bytes" else f"{v:,.2f}" for v in vals
            ],
            padding=3,
        )
    panel.set_title(unit, loc="left", fontsize=12)
    panel.set_xticks([0, 1], ["Mac", "Linux VPS"])
    panel.set_ylim(0, panel.get_ylim()[1] * 1.18)
    panel.spines[["right", "top"]].set_visible(False)
    panel.set_axisbelow(True)
    panel.yaxis.grid(alpha=0.2)
fig.suptitle(
    "Movement queries from 128 recorded maze decisions",
    x=0.06,
    ha="left",
    fontweight="bold",
    fontsize=16,
)
handles, labels = panels[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
fig.tight_layout(rect=[0, 0.10, 1, 0.90])
fig.savefig(out / "movement-queries.png", dpi=155)
