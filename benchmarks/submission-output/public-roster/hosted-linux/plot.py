"""Plot how much real time the organizer used per minute of observed game time."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
GAMES = ("Off Line", "Blarglike", "Cavebots", "Asteroid Capitalist")


def draw(output):
    source = BENCH / "racing-health/car-ink-bounds/stock-linux/results.json"
    earlier = json.loads(source.read_bytes())["stock"]["games"]
    labels = ("Earlier Debian guest", "Hosted x86-64", "Hosted ARM64")
    series = [earlier] + [json.loads((HERE / arch / "summary.json").read_bytes())["full"]["games"]
                          for arch in ("x86_64", "aarch64")]
    colors = ("#909aa4", "#216b76", "#b75431")
    fig, axes = plt.subplots(1, 4, figsize=(10.8, 3.35), sharey=True)
    maximum = max(60 * r["episode_wall_s"] / r["game_s"] for rows in series for r in rows if r["game_s"])
    for i, (name, ax) in enumerate(zip(GAMES, axes, strict=True)):
        for j, (rows, color) in enumerate(zip(series, colors, strict=True)):
            row = rows[i]
            assert row["game"] == earlier[i]["game"] and row["game_s"] > 0
            seconds = 60 * row["episode_wall_s"] / row["game_s"]
            ax.bar(j, seconds, color=color, width=.69)
            ax.text(j, seconds + maximum*.022, f"{seconds:.1f}", ha="center", va="bottom", fontsize=9)
        ax.axhline(60, color="#394a51", linestyle=":", linewidth=1)
        ax.set_title(name, fontsize=11, fontweight="bold", pad=10)
        ax.set_xticks([])
        ax.set_ylim(0, maximum * 1.18)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_ylabel("Real seconds per game minute", fontsize=10)
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in colors], labels,
               loc="lower center", ncol=3, frameon=False, fontsize=10)
    fig.suptitle("How long one minute of play took", x=.057, ha="left", fontsize=16, fontweight="bold")
    fig.subplots_adjust(top=.77, bottom=.16, left=.078, right=.985, wspace=.15)
    fig.savefig(output, dpi=150, facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    draw(cli.parse_args().output)
