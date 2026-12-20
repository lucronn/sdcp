"""Plot the recorded maze picture next to its two original gateway times."""

from io import BytesIO
import json
from pathlib import Path
import tarfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent


def main():
    pair = json.loads((HERE / "results.json").read_bytes())["historical"]["pair"]
    with tarfile.open(HERE.parent / "profiled.tar.xz") as arc:
        with Image.open(BytesIO(arc.extractfile("timed-6688.jpg").read())) as pic:
            screen = pic.convert("RGB")
    fig, (game, plot) = plt.subplots(
        1, 2, figsize=(10, 4.15), gridspec_kw={"width_ratios": [1.5, 1]}
    )
    fig.subplots_adjust(left=0.025, right=0.97, bottom=0.22, top=0.80, wspace=0.19)
    fig.suptitle(
        "Same maze picture. Same left arrow.",
        fontsize=19,
        fontweight="bold",
        x=0.025,
        ha="left",
    )
    game.imshow(screen)
    game.axis("off")
    game.set_title("465,439 bytes at both decisions", fontsize=11, loc="left")
    xs = [pair[str(f)]["prepare_ms"] for f in (6684, 6688)]
    plot.set_xscale("log")
    plot.set_xlim(0.4, 3100)
    plot.set_ylim(-0.6, 1.6)
    for y, x, color, label in (
        (1, xs[0], "#2b6970", "0.687 ms"),
        (0, xs[1], "#a54c2e", "1,454 ms"),
    ):
        plot.hlines(y, 0.4, x, color=color, linewidth=3)
        plot.scatter([x], [y], color=color, s=62, zorder=3)
        plot.annotate(
            label,
            (x, y),
            xytext=(0, 13),
            textcoords="offset points",
            ha="center",
            color=color,
            fontweight="bold",
        )
    plot.set_yticks([1, 0], ["Frame 6684", "Frame 6688"])
    plot.set_xticks([1, 10, 100, 1000], ["1", "10", "100", "1,000"])
    plot.grid(axis="x", alpha=0.2)
    plot.spines[["top", "right", "left"]].set_visible(False)
    plot.tick_params(axis="y", length=0)
    plot.set_title("Time to prepare the request", fontsize=11, loc="left")
    plot.set_xlabel("Milliseconds · logarithmic scale")
    fig.text(
        0.025,
        0.044,
        "July 23 practice board  ·  Eight decision slots passed after frame 6688.",
        fontsize=10,
    )
    fig.savefig(HERE / "same-picture.png", dpi=155, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
