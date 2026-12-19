"""Draw each paired opening from the checked first-turn clocks."""

import json
import sys
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(source, target):
    results = json.loads(source.read_bytes())
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.7))
    fig.subplots_adjust(
        top=0.86, bottom=0.10, left=0.09, right=0.98, hspace=0.6, wspace=0.28
    )
    fig.suptitle(
        "What changed on the first racing move?", x=0.09, ha="left", fontsize=20
    )
    colors = ("#0a6259", "#bb673d", "#527299", "#795975")
    for row, host in enumerate(("mac", "linux")):
        starts = {r["tag"]: r for r in results[host]["starts"]}
        for col, (field, label) in enumerate(
            (("thread_cpu_ms", "Player CPU"), ("relay_ms", "Whole reply"))
        ):
            ax = axes[row, col]
            lines = []
            for i, color in enumerate(colors, 1):
                values = [
                    starts[f"{i:02}-{role}"]["first"][field]
                    for role in ("parent", "trial")
                ]
                lines.append(values)
                ax.plot(
                    [0, 1],
                    values,
                    "-o",
                    color=color,
                    linewidth=1.3,
                    markersize=5,
                    alpha=0.8,
                )
            before, after = (median(x[i] for x in lines) for i in (0, 1))
            platform = "Mac" if host == "mac" else "Linux"
            ax.set_title(
                f"{platform} · {label}",
                loc="left",
                fontweight="bold",
                fontsize=13,
                pad=24,
            )
            ax.text(
                0,
                1.01,
                f"Median   {before:.1f} → {after:.1f} ms",
                transform=ax.transAxes,
                fontsize=10,
                ha="left",
                va="bottom",
                color="#38424a",
            )
            ax.set_xticks([0, 1], ["Original", "Preloaded"])
            ax.set_xlim(-0.18, 1.18)
            ax.set_ylim(bottom=0)
            ax.set_ylabel("Milliseconds")
            ax.grid(axis="y", alpha=0.24)
            ax.spines[["top", "right"]].set_visible(False)
    fig.text(
        0.09,
        0.03,
        "Each line connects two fresh starts on the same course. Both players used the same game deadlines.",
        fontsize=10,
    )
    fig.savefig(target, dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw(*(Path(s) for s in sys.argv[1:]))
