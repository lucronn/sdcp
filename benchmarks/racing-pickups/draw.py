"""Show the two visual cases that determine whether a blue region earns healing credit."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from course_pictures import inspect
from optics import HERE, SOURCE, observations
from road_pixels import track_image


def draw(target):
    reads = {r["frame"]: r for r in observations()}
    a, b = reads[156], reads[164]
    [case] = [
        row for row in inspect() if row["parent_points"] > row["candidate_points"]
    ]
    cases = (
        (
            "Before collection",
            SOURCE / "opening/00156.jpg",
            (144, 195, 177, 228),
            a["collected_square"],
            "Intact healing square",
        ),
        (
            "After collection",
            SOURCE / "opening/00164.jpg",
            (142, 211, 187, 256),
            b["collected_square"],
            "Blue fragments",
        ),
        (
            "On a generated course",
            HERE / "course-pictures" / f"{case['seed']}-{case['frame']}.jpg",
            (114, 0, 147, 33),
            {"blue": case["raw_blue"], "supported": case["supported_blue"]},
            "Pickup behind an obstacle",
        ),
    )
    fig = plt.figure(figsize=(9.1, 4.8), facecolor="#f8f5ec")
    fig.text(
        0.045,
        0.90,
        "When does blue count as a pickup?",
        fontsize=20,
        color="#20352e",
        weight="bold",
    )
    fig.text(
        0.045,
        0.815,
        "The candidate looks for a solid 5 × 5 patch of blue inside each mark.",
        fontsize=11,
        color="#40564c",
    )
    for i, (label, path, box, count, note) in enumerate(cases):
        x = 0.045 + i * 0.322
        fig.text(x, 0.705, label, fontsize=12, weight="bold", color="#20352e")
        ax = fig.add_axes([x, 0.245, 0.245, 0.41])
        ax.imshow(track_image(path.read_bytes()).crop(box), interpolation="nearest")
        ax.set_axis_off()
        fig.text(
            x,
            0.165,
            f"{count['supported']} of {count['blue']} blue pixels kept",
            fontsize=11.5,
            weight="bold",
            color="#294b43",
        )
        fig.text(x, 0.1, note, fontsize=10.2, color="#40564c")
    fig.savefig(target, dpi=145, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
