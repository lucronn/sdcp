"""Plot the full-player CPU measurements from each of the five held-out passes."""

import json
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

HERE = Path(__file__).resolve().parent
BASELINE = "#666d78"
OWNED = "#007a69"


def draw():
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.2), sharey=True)
    fig.subplots_adjust(left=0.10, right=0.97, top=0.73, bottom=0.24, wspace=0.17)
    for axis, host, name in zip(
        axes, ("mac", "linux"), ("Mac", "Linux VM"), strict=True
    ):
        data = json.loads((HERE / (host + "-paired.json")).read_bytes())
        times = []
        for role in (3, 4):
            times.append(
                [
                    sum(row[role][0] for row in data["samples"] if row[0] == rep)
                    / data["turns"]
                    / 1e6
                    for rep in range(data["repeats"])
                ]
            )
        for y, (old, candidate) in enumerate(zip(*times), 1):
            axis.plot([old, candidate], [y, y], color="#c5cbd0", lw=2, zorder=1)
            axis.scatter(
                old,
                y,
                s=48,
                facecolor="white",
                edgecolor=BASELINE,
                linewidth=1.7,
                zorder=2,
            )
            axis.scatter(candidate, y, s=48, color=OWNED, zorder=3)
        reduction = 100 * (1 - median(times[1]) / median(times[0]))
        axis.set_title(
            f"{name}     {reduction:.1f}% less CPU",
            loc="left",
            fontweight="bold",
            fontsize=12,
        )
        axis.set_xlim(0, 3.55)
        axis.set_ylim(5.6, 0.4)
        axis.set_yticks(range(1, 6))
        axis.xaxis.set_major_locator(MultipleLocator(1))
        axis.grid(axis="x", color="#e6e8e9")
        axis.spines[:].set_visible(False)
        axis.tick_params(length=0, pad=5, labelcolor="#424a50")
        axis.set_xlabel("CPU milliseconds per decision", fontsize=10, labelpad=7)
    axes[0].set_ylabel("Replay pass")
    fig.suptitle(
        "Same racing decisions, less CPU",
        x=0.10,
        y=0.96,
        ha="left",
        fontsize=18,
        fontweight="bold",
    )
    fig.text(
        0.10,
        0.85,
        "449 organizer decisions per pass. The two players took turns going first on every frame.",
        fontsize=10,
        color="#424a50",
    )
    fig.legend(
        handles=[
            Line2D(
                [],
                [],
                marker="o",
                linestyle="",
                color=BASELINE,
                markerfacecolor="white",
                markeredgewidth=1.5,
                label="Installed player",
            ),
            Line2D(
                [],
                [],
                marker="o",
                linestyle="",
                color=OWNED,
                label="Independent mask buffers",
            ),
        ],
        frameon=False,
        ncols=2,
        loc="lower left",
        bbox_to_anchor=(0.085, 0.015),
    )
    fig.savefig(HERE / "decision-cpu.png", dpi=150, facecolor="white")


if __name__ == "__main__":
    draw()
