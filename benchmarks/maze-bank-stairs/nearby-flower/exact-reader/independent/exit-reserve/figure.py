"""Plot the first-attempt score histories from the four archived turn ledgers."""
import json
from pathlib import Path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

HERE = Path(__file__).resolve().parent


def score_history(archive):
    with tarfile.open(archive) as tape:
        turns = map(json.loads, tape.extractfile("turns.jsonl"))
        practice = json.load(tape.extractfile("practice.json"))
        minutes, points = [0], [0]
        for row in turns:
            score = (row.get("hud") or {}).get("score", 0)
            if score > points[-1]:
                minutes.append(row["seconds"] / 60)
                points.append(score)
    assert practice["game_s"] == 600 and points[-1] == practice["displayed_peak"]["score"]
    return minutes + [10], points + [points[-1]]


def draw():
    histories = {label: score_history(path) for label, path in {
        "Parent": HERE.parent / "mac/november-trial.tar.xz",
        "Installed": HERE.parent / "mac/november-selected.tar.xz",
        "Two moves": HERE / "two.tar.xz", "Three moves": HERE / "three.tar.xz",
    }.items()}
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.6), sharey=True, layout="constrained")
    floor = max(data[1][-1] for data in histories.values())
    colors = {"Parent": "#585d68", "Installed": "#ab5822", "Two moves": "#066d83", "Three moves": "#066d83"}
    fig.suptitle("Best score visible on the November maze", x=0.02, ha="left", fontweight="bold", fontsize=17)
    for ax, label in zip(axes, ("Two moves", "Three moves"), strict=True):
        for name, style in (("Parent", ":"), ("Installed", "--"), (label, "-")):
            times, scores = histories[name]
            ax.step(times, scores, where="post", color=colors[name], linestyle=style,
                    linewidth=2.1, label=f"{name}   {scores[-1]:,}")
        ax.set_title(label + " to catch a flower", loc="left", fontsize=12)
        ax.set_xlim(0, 10.05)
        ax.set_ylim(0, floor * 1.12)
        ax.set_xlabel("Game minutes")
        ax.set_xticks(range(0, 11, 2))
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.grid(axis="y", alpha=.23)
        ax.spines[["right", "top"]].set_visible(False)
        ax.legend(loc="upper left", frameon=False, fontsize=9)
    axes[0].set_ylabel("Best pictured score")
    fig.savefig(HERE / "score-history.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    draw()
