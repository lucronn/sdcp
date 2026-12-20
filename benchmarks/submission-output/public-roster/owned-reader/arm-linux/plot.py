"""Plot the two recorded short circuits from the independently rebuilt result."""

import json
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
titles = {
    "off_line": "Off Line",
    "blarglike": "Blarglike",
    "cavebots": "Cavebots",
    "asteroid_capitalist": "Asteroid Capitalist",
}
rows = json.loads((HERE / "results.json").read_text())["comparison"]
fig, ax = plt.subplots(figsize=(8.0, 3.9), constrained_layout=True)
positions = list(range(len(rows)))
for key, offset, label, color in (
    ("x86_desktop_wall_s", -0.17, "Shared x86 VPS desktop", "#476582"),
    ("arm_worker_wall_s", 0.17, "Dedicated ARM Linux VM on Mac", "#007d71"),
):
    bars = ax.barh([p + offset for p in positions], [r[key] for r in rows], 0.27,
                   label=label, color=color, zorder=2)
    ax.bar_label(bars, labels=[f"{r[key]:.1f}" for r in rows], padding=4, fontsize=9)
ax.axvline(42, color="#9a4b18", linestyle="--", linewidth=1.4, label="Full-game pace (42 s)")
ax.set_yticks(positions, labels=[titles[r["game"]] for r in rows])
ax.invert_yaxis()
ax.set_xlim(0, max(max(r["x86_desktop_wall_s"], r["arm_worker_wall_s"]) for r in rows) * 1.15)
ax.grid(axis="x", color="#d5dce1", linewidth=0.5, zorder=0)
ax.tick_params(length=0, pad=5)
ax.spines[:].set_visible(False)
ax.set_xlabel("Wall seconds per 30 game seconds")
fig.suptitle("How long did each game take on Linux?", fontsize=16, fontweight="bold")
handles, labels = ax.get_legend_handles_labels()
fig.legend(handles, labels, loc="outside lower center", ncols=3, frameon=False, fontsize=8.5)
fig.savefig(HERE / "roster-times.png", dpi=160, facecolor="white")
