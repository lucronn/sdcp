"""Draw the four observed pairs for each host from the reconciled measurements."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent


def draw():
    data = json.loads((HERE / "results.json").read_bytes())["hosts"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.25), sharex=True, sharey=True)
    ink, teal = "#455064", "#087c77"
    for ax, key in zip(axes, ("mac", "linux"), strict=True):
        runs = data[key]["runs"]
        for i in range(1, 5):
            control, trial = [
                runs[f"{i:02}-{role}"]["launch_to_ack_ms"] / 1000
                for role in ("control", "trial")
            ]
            ax.plot([control, trial], [i, i], color="#b6c2ca", lw=2)
            for x, color, dy in ((control, ink, 0.14), (trial, teal, -0.14)):
                ax.scatter(x, i, c=color, s=33, zorder=3)
                ax.text(
                    x,
                    i + dy,
                    f"{x:.1f}",
                    fontsize=8,
                    color=color,
                    ha="center",
                    va="top" if dy > 0 else "bottom",
                )
        ax.set_title("Mac" if key == "mac" else "VPS", fontweight="bold")
        ax.set_ylim(4.48, 0.52)
        ax.set_yticks([1, 2, 3, 4], labels=["Pair 1", "Pair 2", "Pair 3", "Pair 4"])
        ax.xaxis.set_major_locator(MaxNLocator(5))
        ax.grid(axis="x", alpha=0.18)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_xlabel("Seconds from launch to confirmed Space input")
    fig.suptitle("Time to start the same race", fontweight="bold", y=0.99)
    legend = [
        Line2D([0], [0], marker="o", linestyle="none", color=color, label=text)
        for color, text in ((ink, "Installed launcher"), (teal, "Overlapped imports"))
    ]
    fig.legend(handles=legend, loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0.02, 0.10, 0.98, 0.93))
    fig.savefig(HERE / "paired-launches.png", dpi=155, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    draw()
