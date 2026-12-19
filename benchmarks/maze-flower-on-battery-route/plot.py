"""Draw the original April picture and the charge shown after the two actual routes."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
read_picture = run_path(str(HERE.parent / "maze-exits/maze_pixels.py"))["read_picture"]


def turns(folder):
    records = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))[
        "turns"
    ]
    return {r["frame"]: r for r in records}


def render(target):
    day = "2026-04-24"
    old = turns(HERE.parent / "maze-week-later" / (day + "-trial"))
    new = turns(HERE / day)
    start = 9744
    assert old[start]["image_sha256"] == new[start]["image_sha256"]
    assert (old[start]["key"], new[start]["key"]) == ("ArrowLeft", "ArrowRight")
    gain = next(
        f
        for f in sorted(new)
        if f > start
        and new[f].get("hud")
        and new[f]["hud"]["nutrients"] > new[start]["hud"]["nutrients"]
    )
    assert new[gain]["hud"]["floor"] == new[start]["hud"]["floor"]
    digest = new[start]["image_sha256"]
    path = HERE / day / "pictures" / (digest + ".jpg")
    board, hud = read_picture(path)
    assert sha256(path.read_bytes()).hexdigest() == digest and hud == new[start]["hud"]
    assert (
        board[10 * 30 + 12] == "@"
        and board[11 * 30 + 14] == "f"
        and board[13 * 30 + 15] == "b"
    )
    with Image.open(path) as image:
        tile = min(image.width / 30, image.height / 22)
        left = (image.width - 30 * tile) / 2
        top = (image.height - 20 * tile) / 2
        box = (left + 9 * tile, top + 7 * tile, left + 18 * tile, top + 16 * tile)
        crop = image.crop(tuple(round(n) for n in box)).convert("RGB")
    fig, (arena, gauge) = plt.subplots(
        1, 2, figsize=(9.8, 4.45), gridspec_kw={"width_ratios": [1, 1.4]}
    )
    fig.subplots_adjust(left=0.052, right=0.95, top=0.77, bottom=0.16, wspace=0.29)
    fig.suptitle("One turn toward the flower", x=0.05, y=0.97, ha="left", fontsize=22)
    fig.text(0.052, 0.85, "April maze   /   Floor 72", color="#44545d", fontsize=11)
    arena.imshow(crop, extent=(9, 18, 16, 7))
    arena.axis("off")
    for text, spot, label in (
        ("Player", (12.5, 10.5), (9.45, 9.25)),
        ("Flower", (14.5, 11.5), (16.9, 10.45)),
        ("Battery", (15.5, 13.5), (12.6, 14.85)),
    ):
        arena.annotate(
            text,
            spot,
            xytext=label,
            color="white",
            fontsize=9,
            ha="center",
            bbox=dict(facecolor="#10293a", edgecolor="none", pad=2),
            arrowprops=dict(arrowstyle="-", color="white", lw=0.9, shrinkB=9),
        )
    frames = list(range(start, gain + 1, 4))
    for records, name, color in ((old, "Left", "#9a6038"), (new, "Right", "#087161")):
        times = [(f - start) / 20 for f in frames]
        charge = [records[f]["hud"]["battery"] for f in frames]
        gauge.step(times, charge, where="post", color=color, lw=2.3, label=name)
        gauge.scatter([times[-1]], [charge[-1]], color=color, s=24)
        gauge.annotate(
            f"{name}   {charge[-1]}",
            (times[-1], charge[-1]),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            color=color,
            fontsize=10,
            fontweight="bold",
        )
    gauge.set_title(
        "Charge shown in the game", loc="left", fontweight="bold", fontsize=13
    )
    gauge.set_xlim(-0.04, times[-1] + 0.36)
    gauge.set_ylim(
        min(old[gain]["hud"]["battery"], new[gain]["hud"]["battery"]) - 2,
        max(old[gain]["hud"]["battery"], new[gain]["hud"]["battery"]) + 2,
    )
    gauge.set_xticks([0, 0.4, 0.8, 1.2])
    gauge.set_xlabel("Game seconds after the first arrow")
    gauge.grid(axis="y", alpha=0.22)
    gauge.spines[["top", "right"]].set_visible(False)
    fig.savefig(target, dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
