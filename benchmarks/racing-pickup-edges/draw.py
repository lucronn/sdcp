"""Draw the actual board regions from the earlier three regressions and the organizer cloud."""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "racing-pickups"
sys.path.insert(0, str(HERE.parent))
from road_pixels import track_image


def draw(path):
    result = json.loads((HERE / "regressions.json").read_bytes())
    case = result["partials"]
    files = [PRIOR / "course-pictures" / f"{r['seed']}-{r['frame']}.jpg" for r in case]
    files.append(PRIOR / "races/a/parent/opening/00096.jpg")
    labels = [
        "Behind an obstacle",
        "At the top edge",
        "Beside an obstacle",
        "After collection",
    ]
    boxes = [
        (115, 0, 143, 28),
        (127, 0, 155, 28),
        (120, 124, 148, 152),
        (103, 123, 151, 171),
    ]
    notes = [f"{r['visible']} blue pixels kept" for r in case] + [
        "0 of 70 blue pixels kept"
    ]
    fig, axes = plt.subplots(1, 4, figsize=(10.4, 3.5), facecolor="#fbfaf6")
    fig.subplots_adjust(left=0.035, right=0.975, top=0.74, bottom=0.17, wspace=0.13)
    fig.text(
        0.036,
        0.88,
        "Which blue pixels can the racer use?",
        color="#182e2c",
        fontsize=21,
        weight="bold",
    )
    for ax, file, box, label, note in zip(
        axes, files, boxes, labels, notes, strict=True
    ):
        ax.imshow(track_image(file.read_bytes()).crop(box), interpolation="nearest")
        ax.set_title(label, fontsize=11, loc="left", color="#182e2c")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_xlabel(note, fontsize=10, color="#314d49")
    fig.savefig(path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
