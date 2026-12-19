"""Plot the score shown during each of the verified ten-minute maze games."""
import gzip
import json
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

HERE = Path(__file__).resolve().parent


def render(report, output):
    data = json.loads(report.read_bytes())
    pairs = data.get("pairs", [data])
    fig, axes = plt.subplots(len(pairs), 1, squeeze=False, figsize=(9, 1.2 + 2.6 * len(pairs)))
    fig.subplots_adjust(top=1-.75/fig.get_figheight(), bottom=.52/fig.get_figheight(),
                        left=.10, right=.97, hspace=.50)
    fig.suptitle("Ten minutes on each held-out maze", x=.10, ha="left", fontsize=19)
    colors = {"selected": "#136560", "trial": "#a34417"}
    for (ax,), pair in zip(axes, pairs, strict=True):
        date = pair["date"]
        for role, style in (("selected", "-"), ("trial", "--")):
            folder = HERE / f"{date}-{role}"
            with gzip.open(folder / "run.json.gz") as file:
                rows = json.load(file)["turns"]
            times = [r["seconds"] / 60 for r in rows]
            points = [r["hud"]["score"] if r.get("hud") else math.nan for r in rows]
            best = pair[role]["points"]
            assert max(p for p in points if math.isfinite(p)) == best
            label = "Selected player" if role == "selected" else "July trial"
            ax.plot(times, points, style, color=colors[role],
                    linewidth=1.9 if role == "selected" else 1.4, label=label)
            ax.scatter(pair[role]["peak_frame"]/1200, best, color=colors[role],
                       s=39 if role == "selected" else 15, zorder=4)
        ax.set_title(date, loc="left", fontsize=12, fontweight="bold")
        ax.set_title(f'Peak points   {pair["selected"]["points"]:,} selected   /   {pair["trial"]["points"]:,} trial',
                     loc="right", fontsize=10)
        ax.set_xlim(0, 10)
        ax.set_ylim(bottom=0)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4, integer=True))
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.set_ylabel("Shown points")
        ax.grid(axis="y", color="#dddddd", linewidth=.7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=9)
    axes[-1, 0].set_xlabel("Game time in minutes")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(.98, 1), ncol=2, frameon=False)
    fig.savefig(output, dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    render(*map(Path, sys.argv[1:]))
