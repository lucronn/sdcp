"""Draw the paired VPS first replies and the time charged to startup."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent


def draw():
    rows = json.loads((HERE / "results.json").read_bytes())["hosts"]["linux"]["starts"]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.5), dpi=155)
    fig.subplots_adjust(left=0.11, right=0.97, bottom=0.22, top=0.72, wspace=0.32)
    fig.suptitle(
        "The first reply got faster. Startup varied by seconds.",
        x=0.09,
        y=0.98,
        ha="left",
        fontsize=16,
        fontweight="bold",
    )
    colors = {"parent": "#505969", "trial": "#007a73"}
    for ax, (key, divisor, title, units) in zip(
        axes,
        (
            ("gateway_ms", 1, "First reply", "Milliseconds"),
            (
                "startup_plus_reply_ms",
                1000,
                "Launch to listener + first reply",
                "Seconds",
            ),
        ),
        strict=True,
    ):
        all_values = [r[key] / divisor for values in rows.values() for r in values]
        ax.set_xlim(0, max(all_values) * 1.18)
        for i in range(2):
            left, right = (rows[role][i][key] / divisor for role in ("parent", "trial"))
            ax.plot([left, right], [i, i], color="#b8c1c5", lw=2, zorder=1)
            for role, x in (("parent", left), ("trial", right)):
                ax.scatter(x, i, s=56, color=colors[role], zorder=2)
                ax.annotate(
                    f"{x:.1f}",
                    (x, i),
                    xytext=(0, 10 if role == "parent" else -17),
                    textcoords="offset points",
                    ha="center",
                    fontsize=9,
                    color=colors[role],
                )
        ax.set_ylim(1.5, -0.55)
        ax.set_yticks([0, 1], ["Pair 1", "Pair 2"])
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", pad=9)
        ax.set_xlabel(units, fontsize=9)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.grid(axis="x", color="#e2e6e8", lw=0.65)
        ax.set_axisbelow(True)
        for side in ("left", "top", "right"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color("#b8c1c5")
        ax.tick_params(axis="both", length=0, labelsize=9)
    legend = [
        Line2D([], [], marker="o", linestyle="none", color=colors[r], label=label)
        for r, label in (
            ("parent", "Selected notebook"),
            ("trial", "Prepared image readers"),
        )
    ]
    fig.legend(handles=legend, loc="lower center", ncol=2, frameon=False, fontsize=9)
    fig.savefig(HERE / "paired-starts.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw()
