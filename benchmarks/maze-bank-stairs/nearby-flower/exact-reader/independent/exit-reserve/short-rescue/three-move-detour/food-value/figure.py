"""Plot the observed scores and the new player's score screens from the two live games."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from math import ceil
from pathlib import Path
from runpy import run_path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent


def draw():
    fig, axes = plt.subplots(2, 2, figsize=(10.8, 6.5), height_ratios=(1.5, 1))
    fig.subplots_adjust(left=.135, right=.97, top=.82, bottom=.08, hspace=.17, wspace=.38)
    fig.suptitle("Live maze scores on two known boards", fontsize=22, weight="bold", x=.04, ha="left", y=.97)
    fig.text(.04, .88, "One ten-minute organizer game per notebook and board. The pictures show the new player's highest scores.",
             fontsize=10.5, color="#404040")
    for i, (board, title) in enumerate((("april-11", "April 11"), ("june-08", "June 8"))):
        card = json.loads((HERE / (board + ".json")).read_bytes())
        previous = json.loads((HERE.parent / "fresh-boards" / (board + ".json")).read_bytes())
        with tarfile.open(HERE / (board + "-priced.tar.xz")) as archive:
            point = json.load(archive.extractfile("practice.json"))["practice_score"]["picture"]
            jpeg = archive.extractfile(point["image"]).read()
            assert sha256(jpeg).hexdigest() == point["sha256"] and point["score"] == card["peak"]["score"]
            with Image.open(BytesIO(jpeg)) as image:
                axes[0, i].imshow(image, interpolation="lanczos")
        screen, bars = axes[:, i]
        screen.set_axis_off()
        screen.set_title(title, fontsize=15, loc="left", weight="bold", pad=5)
        scores = [previous["selected"]["peak"]["score"], previous["candidate"]["peak"]["score"], point["score"]]
        bars.barh(range(3), scores, color=["#a4abb0", "#b08669", "#086d65"], height=.56)
        bars.set_yticks(range(3), ["Installed", "Earlier trial", "New trial"])
        bars.invert_yaxis()
        for row, score in enumerate(scores):
            bars.text(score + 85, row, f"{score:,}", va="center", weight="bold" if row == 2 else "normal")
        bars.set(xlim=(0, max(7000, max(scores) * 1.15)), xlabel="Peak score")
        bars.spines[["top", "right", "left"]].set_visible(False)
        bars.tick_params(axis="y", length=0)
    limit = ceil(max(ax.get_xlim()[1] for ax in axes[1]) / 1000) * 1000
    for bars in axes[1]:
        bars.set_xlim(0, limit)
    fig.savefig(HERE / "live-scores.png", facecolor="white", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--independent", action="store_true")
    modes.add_argument("--holdout", action="store_true")
    args = parser.parse_args()
    if args.independent or args.holdout:
        compare = run_path(str(HERE.parent / "fresh-boards/figure.py"))["draw"]
        if args.holdout:
            compare(folder=HERE, boards=(("december-holdout", "December 21"),),
                    heading="Final maze comparison", output="holdout-scores.png")
        else:
            compare(folder=HERE, boards=(("december-11", "December 11"), ("june-19", "June 19")),
                    heading="Two independent maze boards", output="independent-scores.png")
    else:
        draw()
