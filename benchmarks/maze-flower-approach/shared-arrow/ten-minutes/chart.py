"""Plot pictured best scores and the times each player's attempts began."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from audit import HERE, ledger, read
from matplotlib import font_manager
from matplotlib.ticker import MaxNLocator

PLAYERS = (("parent", "Selected notebook", "#355e9e"), ("trial", "Early-arrow trial", "#007b5f"))


def draw(runs, audits, destination):
    for name in ("dm-sans.ttf", "dm-sans-bold.ttf"):
        font_manager.fontManager.addfont(HERE.parents[3] / "site/fonts" / name)
    plt.rcParams.update(
        {
            "font.family": "DM Sans",
            "font.size": 12,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.labelcolor": "#273846",
            "xtick.color": "#415462",
            "ytick.color": "#415462",
        }
    )
    fig, (scores, restarts) = plt.subplots(
        2, sharex=True, figsize=(10.4, 6.4), gridspec_kw={"height_ratios": [4, 1]}, layout="constrained"
    )
    fig.suptitle("Ten minutes on the October maze", x=0.095, ha="left", fontsize=22, weight="bold")
    for i, (role, label, color) in enumerate(PLAYERS):
        rows = ledger(runs / role)
        report = read(audits / role / "audit.json")
        times, values = [0], [0]
        for row in rows:
            hud = row.get("hud")
            if hud and hud["score"] > values[-1]:
                times.append(row["seconds"] / 60)
                values.append(hud["score"])
        times.append(report["game_s"] / 60)
        values.append(values[-1])
        scores.step(
            times,
            values,
            where="post",
            color=color,
            linewidth=2.1,
            linestyle="--" if role == "parent" else "-",
            label=f"{label}  ·  {values[-1]:,} points",
            zorder=3 if role == "parent" else 2,
        )
        starts = [
            attempt["opening"]["seconds"] / 60
            for attempt in report["attempts"][1:]
            if attempt["opening"]
        ]
        restarts.scatter(starts, [i] * len(starts), color=color, marker="|", s=170, linewidths=2.4)
    scores.set_ylabel("Best pictured score")
    scores.set_ylim(bottom=0)
    scores.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
    scores.grid(axis="y", color="#cfd8dd", alpha=0.65)
    scores.legend(loc="best", frameon=True)
    restarts.set_title("Restart times", loc="left", fontsize=13)
    restarts.set_yticks([0, 1], [p[1] for p in PLAYERS])
    restarts.set_ylim(1.65, -0.65)
    restarts.set_xlim(0, 10)
    restarts.set_xticks(range(11))
    restarts.set_xlabel("Game minutes")
    restarts.grid(axis="x", color="#dce2e5", alpha=0.6)
    fig.savefig(destination, dpi=150, facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "audits", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    draw(a.runs, a.audits, a.output)
