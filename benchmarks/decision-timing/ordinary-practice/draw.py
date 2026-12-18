"""Draw three measured Linux replies using the reconciled ordinary and independent clocks."""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


def draw(results, target):
    data = json.loads(results.read_bytes())["games"]
    cave = data["linux-minute"]["cavebots"]["clocks"]["slowest"]
    race = data["linux-witness"]["off_line"]
    missed = next(row for row in race["clocks"]["gaps"] if row["frame"] == 92)
    traced = next(
        row for row in race["independent"]["before_gaps"] if row["frame"] == 92
    )
    assert missed["gap"]["first"] == 96 and 96 in traced["missing_after"]
    flight = data["linux-witness"]["asteroid_capitalist"]
    delayed = next(row for row in flight["clocks"]["gaps"] if row["frame"] == 516)
    agent_cpu = next(
        row for row in flight["independent"]["before_gaps"] if row["frame"] == 516
    )["same_thread_cpu_ms"]["agent"]
    parts = ("prepare", "ready_to_agent", "agent", "agent_to_return")
    labels = (
        "Build request",
        "Until agent starts",
        "Agent decision",
        "Until reply returns",
    )
    colors = ("#87938c", "#168374", "#373f44", "#b55b32")
    fig, ax = plt.subplots(figsize=(9.2, 4.0))
    bg = "#fbfaf7"
    ink = "#1d3731"
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    fig.subplots_adjust(left=0.22, right=0.84, top=0.7, bottom=0.34)
    fig.text(
        0.055,
        0.87,
        "Where three slow game replies spent their time",
        fontsize=19,
        weight="bold",
        color=ink,
    )
    fig.text(
        0.055,
        0.79,
        "Each bar shows the share of one VPS reply. Totals are on the right.",
        fontsize=11,
        color="#4b625a",
    )
    summaries = (cave["ms"], missed["intervals_ms"], delayed["intervals_ms"])
    for row, values in enumerate(summaries):
        left = 0
        for part, color in zip(parts, colors, strict=True):
            value = values[part]
            share = value / values["elapsed"]
            ax.barh(row, share, left=left, height=0.56, color=color)
            if value > 40:
                ax.text(
                    left + share / 2,
                    row,
                    f"{value:.1f} ms",
                    color="white",
                    weight="bold",
                    va="center",
                    ha="center",
                    fontsize=11,
                )
            left += share
        ax.annotate(
            f"{values['elapsed']:.1f} ms",
            (left, row),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            color=ink,
            fontsize=10,
        )
    ax.set_yticks([0, 1, 2], ["Cavebots", "Off Line race", "Asteroid Capitalist"])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.03)
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0, pad=9, labelsize=11)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.legend(
        handles=[Patch(color=c, label=t) for c, t in zip(colors, labels, strict=True)],
        loc="center left",
        bbox_to_anchor=(0.045, 0.21),
        ncol=4,
        frameon=False,
        fontsize=9,
        handlelength=1.1,
        columnspacing=1.3,
    )
    fig.text(
        0.055,
        0.075,
        f"The asteroid decision stayed open for {delayed['intervals_ms']['agent']:.0f} ms. Its calling thread used {agent_cpu:.1f} ms of CPU.",
        fontsize=10,
        color="#4b625a",
    )
    fig.savefig(target, dpi=155, facecolor=bg)
    plt.close(fig)


if __name__ == "__main__":
    draw(*map(Path, sys.argv[1:]))
