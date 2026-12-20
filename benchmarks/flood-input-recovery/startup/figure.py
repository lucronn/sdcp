"""Draw the recorded Linux reply that preceded the missing picture and its repeats."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt

HERE = Path(__file__).resolve().parent


def draw():
    first = json.loads((HERE / "first.json").read_bytes())
    release = json.loads((HERE / "qualification.json").read_bytes())
    pair = first["hosts"]["linux"]
    rows = [
        ("Previous run", pair["control"]["focal"]),
        ("Cleanup before play", pair["trial"]["focal"]),
    ]
    if "linux_fresh_process" in release["repeats"]:
        rows.append(
            (
                "Fresh repeat",
                release["repeats"]["linux_fresh_process"]["trial"]["focal"],
            )
        )
    rows = [(s, v) for s, v in rows if v is not None]
    fig, ax = plt.subplots(
        figsize=(8.4, 3.0 if len(rows) == 2 else 3.55), layout="constrained"
    )
    colors = ["#aa4a2c", "#207268", "#91a6ac"]
    labels = ["In garbage collection", "Other player time", "Gateway and handoff"]
    for i, (title, turn) in enumerate(rows):
        widths = [
            turn["collection_ms"],
            turn["callback_ms"] - turn["collection_ms"],
            turn["round_trip_ms"] - turn["callback_ms"],
        ]
        left = 0
        for number, (span, color) in enumerate(zip(widths, colors, strict=True)):
            ax.barh(
                i,
                max(0, span),
                left=left,
                height=0.48,
                color=color,
                label=labels[number] if i == 0 else None,
            )
            left += span
        ax.text(
            left + 2.3, i, f"{turn['round_trip_ms']:.2f} ms", va="center", fontsize=10
        )
    ax.axvline(150, color="#573d35", linestyle="--", lw=1)
    ax.set_xlim(0, max(185, max(t["round_trip_ms"] for _, t in rows) + 30))
    ax.set_yticks(list(range(len(rows))), labels=[name for name, _ in rows])
    ax.invert_yaxis()
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xlabel(
        "Elapsed time for one reply (ms) · dashed line is the original 150 ms handoff budget",
        fontsize=9,
    )
    ax.tick_params(axis="y", length=0)
    ax.legend(
        loc="upper left", bbox_to_anchor=(0, 1.26), ncols=3, frameon=False, fontsize=9
    )
    fig.suptitle(
        "Same maze picture and right arrow on Linux",
        x=0.03,
        ha="left",
        fontweight="bold",
    )
    fig.savefig(HERE / "maze-reply.png", dpi=155, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw()
