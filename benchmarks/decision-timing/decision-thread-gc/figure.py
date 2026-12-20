"""Plot the actual maze callback and collection wall clocks for both hosts."""

import gzip
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "source"))
from practice_gc_report import indexed, interval_totals, key, ms


def main():
    fig, axs = plt.subplots(2, 1, figsize=(9.4, 5.4), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.10, right=0.96, bottom=0.13, top=0.80, hspace=0.50)
    fig.suptitle(
        "Python collection during 30 seconds of maze play",
        x=0.10,
        y=0.97,
        ha="left",
        fontsize=17,
        weight="bold",
    )
    other, collection = "#52758b", "#bf531f"
    fig.legend(
        handles=[
            Patch(color=collection, label="Garbage collection"),
            Patch(color=other, label="Other time inside the player"),
        ],
        loc="upper left",
        bbox_to_anchor=(0.09, 0.91),
        frameon=False,
        ncol=2,
    )
    for axis, host, title in zip(
        axs, ("mac", "linux"), ("Mac", "Linux VPS"), strict=True
    ):
        folder = HERE / host
        data = gzip.decompress((folder / "decision-gc.jsonl.gz").read_bytes())
        events = indexed([json.loads(line) for line in data.splitlines()])
        clocks = json.loads(gzip.decompress((folder / "clocks.json.gz").read_bytes()))[
            "blarglike"
        ]
        x = [t["seconds"] for t in clocks]
        gc = [ms(interval_totals(events[key(t["agent_clock"])], t)[0]) for t in clocks]
        total = [ms(t["agent_wall_ns"]) for t in clocks]
        axis.bar(x, gc, color=collection, width=0.15)
        axis.bar(
            x, [v - c for v, c in zip(total, gc)], bottom=gc, color=other, width=0.15
        )
        axis.axvline(25.6, linewidth=1, linestyle="--", color="#222222")
        axis.set_title(title, loc="left", fontsize=11, weight="bold", pad=5)
        axis.set_ylabel("Milliseconds")
        axis.set_axisbelow(True)
        axis.grid(axis="y", color="#dedede", linewidth=0.7)
        axis.spines[["top", "right"]].set_visible(False)
    axs[0].text(
        25.3,
        0.93,
        "Frame 512",
        transform=axs[0].get_xaxis_transform(),
        ha="right",
        va="top",
        fontsize=9,
    )
    axs[1].set(xlim=(-0.2, 30.2), xlabel="Game seconds")
    fig.savefig(HERE / "maze-collections.png", dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
