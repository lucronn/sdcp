"""Draw both authentic playfields from the first detour, with their measured scores."""

import gzip
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "four-games")]
from race_score import read_race_score, read_racing_line
from road_pixels import race_colors, track_image, track_player


def draw(parent, candidate, destination):
    page = plt.figure(figsize=(9.2, 7.8), facecolor="#f6f3eb")
    page.text(
        0.045,
        0.935,
        "An early lead, then a 14-point loss",
        fontsize=22,
        weight="bold",
        color="#20302c",
    )
    page.text(
        0.045,
        0.89,
        "Both cars saw the same road at 7.4 seconds. Here they are at 8.0 seconds.",
        fontsize=10.5,
        color="#3a4b42",
    )
    for i, (name, folder) in enumerate(
        (("Current racer", parent), ("Reserve candidate", candidate))
    ):
        x = 0.05 + i * 0.49
        board = track_image((folder / "opening/00160.jpg").read_bytes())
        screen, score = read_race_score(board)
        colors = race_colors(board)
        cx, cy, _ = track_player(colors.car, colors.filled)
        assert screen == "racing"
        ax = page.add_axes([x, 0.435, 0.405, 0.415])
        ax.imshow(board, interpolation="nearest")
        ax.add_patch(
            Rectangle(
                (cx - 12, cy - 12),
                24,
                24,
                fill=False,
                edgecolor="#10142a",
                linewidth=1.1,
            )
        )
        ax.set_axis_off()
        stripe = read_racing_line(board)
        page.text(x, 0.39, name, fontsize=15, weight="bold", color="#20302c")
        page.text(
            x,
            0.348,
            f"{score} points  ·  {'on' if stripe == 'green' else 'off'} the stripe",
            fontsize=12,
            color="#3a4b42",
        )

    def scores(folder):
        with gzip.open(folder / "turns.jsonl.gz", "rt") as stream:
            rows = map(json.loads, stream)
            return {
                row["seconds"]: row["race_score"]
                for row in rows
                if row["race_score"] is not None
            }

    first, second = map(scores, (parent, candidate))
    turns = sorted(first.keys() & second.keys())
    gap = [second[t] - first[t] for t in turns]
    page.text(
        0.05,
        0.267,
        "Candidate’s lead in points",
        fontsize=13,
        weight="bold",
        color="#20302c",
    )
    ax = page.add_axes([0.105, 0.092, 0.75, 0.147], facecolor="#f6f3eb")
    ax.axhline(0, color="#68756e", lw=0.8)
    ax.step(turns, gap, where="post", color="#246258", lw=1.8)
    ax.scatter(turns[-1], gap[-1], s=16, c="#246258")
    ax.annotate(
        f"{gap[-1]:+d}",
        (turns[-1], gap[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        va="center",
        fontsize=10,
    )
    ax.set(
        xlim=(0, 120),
        ylim=(min(gap) - 2, max(gap) + 2),
        xticks=[0, 30, 60, 90, 120],
        yticks=[-15, -10, -5, 0],
    )
    ax.set_xlabel("Seconds of play", fontsize=10)
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    ax.tick_params(length=0, colors="#455a50", labelsize=9)
    page.savefig(destination, dpi=145, facecolor=page.get_facecolor())
    plt.close(page)


if __name__ == "__main__":
    draw(*map(Path, sys.argv[1:]))
