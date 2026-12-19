"""Plot each paired full-navigator CPU measurement for the recorded July game."""
import json
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

HERE = Path(__file__).resolve().parent
fig, axes = plt.subplots(1, 2, figsize=(8.5, 4.1), sharey=True, layout="constrained")
highest = 0
for ax, host in zip(axes, ("mac", "linux"), strict=True):
    pairs = json.loads((HERE / (host + "-pairs.json")).read_bytes())["pairs"]
    samples = [[pair["readings"][role]["cpu_ns"] / 1e6 for role in ("parent", "candidate")] for pair in pairs]
    highest = max(highest, max(max(pair) for pair in samples))
    for pair in samples:
        ax.plot([0, 1], pair, marker="o", markersize=3.4, lw=1, alpha=.6, color="#52798b")
    middles = list(map(median, zip(*samples, strict=True)))
    ax.plot([0, 1], middles, color="#173541", lw=2.5, marker="o", markersize=5)
    for x, value in enumerate(middles):
        ax.annotate(f"{value:,.0f} ms", (x, value), xytext=(0, 12), textcoords="offset points",
                    ha="center", color="#173541", weight="bold")
    ax.set_title("Mac" if host == "mac" else "Linux VM", loc="left", weight="bold")
    ax.set_xticks([0, 1], ["Original", "Exact board filter"])
    ax.set_xlim(-.27, 1.32)
    ax.yaxis.set_major_locator(MultipleLocator(400))
    ax.grid(axis="y", color="#e0e5e7")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="both", length=0)
axes[0].set_ylabel("CPU time for all 149 decisions (ms)")
axes[0].set_ylim(0, highest * 1.14)
fig.suptitle("Same July maze game, seven paired runs", fontsize=15, weight="bold")
fig.savefig(HERE / "navigator-cpu.png", dpi=165)
