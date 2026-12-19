"""Draw the actual times of verified digs and paid buildings in the two Mac games."""

import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent


def milestones(turns, key):
    if key == "dig":
        return [
            row["seconds"] / 60
            for row in turns
            if row.get("dig_outcome", {}).get("outcome") == "excavated"
        ]
    return [row["seconds"] / 60 for row in turns if "cave_build_spend" in row]


def plot():
    fig, axes = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True, layout="constrained")
    for role, label, color, style in [
        ("control", "Installed", "#274c77", "-"),
        ("trial", "Early smelter", "#ad4b25", "--"),
    ]:
        path = HERE / "games" / ("mac-" + role + ".json.gz")
        with gzip.open(path) as source:
            record = json.load(source)
        for axis, kind in zip(axes, ("dig", "build")):
            times = milestones(record["turns"], kind)
            count = len(times)
            axis.step(
                [0, *times, record["practice"]["game_s"] / 60],
                [0, *range(1, count + 1), count],
                where="post",
                linewidth=2.2,
                color=color,
                linestyle=style,
                label=label,
            )
    for axis, title in zip(axes, ("Confirmed excavations", "Paid buildings")):
        axis.set_title(title, loc="left", fontsize=12)
        axis.set_ylim(bottom=0)
        axis.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
        axis.spines[["right", "top"]].set_visible(False)
        axis.grid(axis="y", color="#dee2e6", linewidth=0.8)
    axes[0].legend(loc="upper left", frameon=False)
    axes[1].set(xlabel="Game minutes", xlim=(0, 10), xticks=range(11))
    fig.suptitle("September Cavebots practice on Mac", fontsize=15)
    fig.savefig(HERE / "ten-minutes.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plot()
