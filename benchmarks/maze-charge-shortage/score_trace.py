"""Draw the two complete April organizer score traces from their photographed HUD readings."""

import gzip
import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

HERE = Path(__file__).resolve().parent


def trace(folder):
    with gzip.open(folder / "run.json.gz") as stream:
        game = json.load(stream)
    return [(r["frame"] / 20, r["hud"]["score"]) for r in game["turns"] if r.get("hud")]


def draw():
    selected = trace(HERE.parent / "maze-next-floor/april-control-repeat")
    trial = trace(HERE / "april")
    with (HERE / "april/pairs.json").open() as f:
        fork = next(
            e["frame"] / 20
            for e in json.load(f)
            if e["witness"] and e["result"] and not e["before"]
        )
    fig, ax = plt.subplots(figsize=(9.4, 4.5), dpi=165)
    fig.patch.set_facecolor("#fcfbf7")
    ax.set_facecolor("#fcfbf7")
    for label, data, color, width, style in (
        ("Selected notebook", selected, "#37465d", 2.1, "-"),
        ("Battery trial", trial, "#c65614", 1.5, "--"),
    ):
        x, y = zip(*data)
        ax.step(
            x, y, where="post", color=color, lw=width, ls=style, label=label, alpha=0.93
        )
        score = max(y)
        at = x[y.index(score)]
        ax.scatter([at], [score], s=34, color=color, zorder=4)
        ax.annotate(
            str(score),
            (at, score),
            xytext=(-3, 9),
            textcoords="offset points",
            ha="center",
            color=color,
            weight="bold",
        )
    ax.axvline(fork, ymin=0.02, ymax=0.76, color="#24796e", lw=1.15, ls=":")
    ax.text(
        fork - 5,
        263,
        "First different\narrow",
        va="center",
        ha="right",
        color="#24665d",
        fontsize=9,
    )
    ax.set(
        xlim=(0, 602),
        ylim=(-5, 387),
        xlabel="Game time (seconds)",
        ylabel="Pictured score",
    )
    ax.xaxis.set_major_locator(MultipleLocator(60))
    ax.yaxis.set_major_locator(MultipleLocator(100))
    ax.grid(axis="y", alpha=0.19)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("bottom", "left"):
        ax.spines[s].set_color("#97a09d")
    ax.legend(loc="upper left", frameon=False, ncols=2, fontsize=9)
    fig.suptitle(
        "The battery detour saved attempt four. The ten-minute best fell.",
        x=0.083,
        y=0.96,
        ha="left",
        weight="bold",
        fontsize=15,
    )
    fig.subplots_adjust(left=0.085, right=0.98, bottom=0.16, top=0.83)
    fig.savefig(HERE / "april-scores.png")
    plt.close(fig)


if __name__ == "__main__":
    draw()
