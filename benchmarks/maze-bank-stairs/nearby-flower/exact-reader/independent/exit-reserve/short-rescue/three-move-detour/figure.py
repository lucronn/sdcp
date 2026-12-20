"""Draw the April 17 junction and the three original maze score pictures."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
QUAL = HERE.parent / "qualification"
SHOW = run_path(str(QUAL / "figure.py"))["show_junction"]
COLORS = ("#72502b", "#007c83")


def draw():
    result = json.loads((HERE / "april-17.json").read_bytes())
    fork = result["comparisons"]["previous_trial"]["first_changed_reply_on_shared_picture"]
    frame = fork["frame"]
    fig, (view, scores) = plt.subplots(1, 2, figsize=(10.6, 4.2), width_ratios=(.9, 1.45))
    fig.subplots_adjust(left=.055, right=.97, bottom=.22, top=.78, wspace=.25)
    with tarfile.open(HERE / "three-move-detour-april-17.tar.xz") as archive:
        original = archive.extractfile(f"fork-{frame}.jpg").read()
        assert sha256(original).hexdigest() == fork["jpeg_sha256"]
        row = next(r for r in map(json.loads, archive.extractfile("turns.jsonl")) if r["frame"] == frame)
    SHOW(view, original, row["maze_tiles"], [(fork["parent_key"], COLORS[0]), (fork["trial_key"], COLORS[1])])
    view.set_title(f"Same screen, floor {row['hud']['floor']}", fontsize=11)
    with tarfile.open(QUAL / "april-17-candidate.tar.xz") as archive:
        previous = [a["peak"]["score"] for a in json.load(archive.extractfile("practice.json"))["maze_attempts"] if a["peak"]]
    current = result["life_peaks"]
    for values, shift, color, label in ((previous, -.19, COLORS[0], "Earlier trial"),
                                        (current, .19, COLORS[1], "New trial")):
        bars = scores.bar([i + shift for i in range(1, len(values) + 1)], values, width=.36, color=color, label=label)
        scores.bar_label(bars, padding=3, fontsize=8)
    scores.set(xticks=range(1, max(len(previous), len(current)) + 1),
               xlabel="Life in the ten-minute game", ylabel="Highest displayed score",
               ylim=(0, max(max(previous), max(current)) * 1.2))
    scores.spines[["top", "right"]].set_visible(False)
    scores.grid(axis="y", alpha=.16)
    scores.set_axisbelow(True)
    scores.legend(loc="upper left", frameon=False, ncols=2, fontsize=9)
    fig.suptitle("April 17 maze practice", x=.055, y=.96, ha="left", fontsize=18, weight="bold")
    uptake = fork["trial_food_before_exit"]
    if uptake:
        fig.text(.055, .055, f"The new trial went right. Food rose from {uptake['before']} to {uptake['after']} after "
                            f"{uptake['acknowledged_keypresses']} accepted keypresses.", fontsize=11)
    fig.savefig(HERE / "april-17.png", dpi=150, facecolor="white")
    plt.close(fig)


def score_pictures():
    points = run_path(str(QUAL.parents[6] / "maze-exits/maze_pixels.py"))
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4))
    fig.subplots_adjust(left=.018, right=.982, top=.82, bottom=.055, wspace=.055)
    for ax, board in zip(axes, ("april-17", "april-24", "september-16"), strict=True):
        result = json.loads((HERE / f"{board}.json").read_bytes())
        with tarfile.open(HERE / f"three-move-detour-{board}.tar.xz") as archive:
            practice = json.load(archive.extractfile("practice.json"))
            opening = practice["maze_attempts"][0]["opening"]
            opening_jpeg = archive.extractfile(opening["image"]).read()
            peak = practice["practice_score"]["picture"]
            image = archive.extractfile(peak["image"]).read()
        assert sha256(image).hexdigest() == peak["sha256"]
        assert sha256(opening_jpeg).hexdigest() == opening["sha256"]
        assert points["printed_date"](BytesIO(opening_jpeg)) == result["date"]
        _, hud = points["read_picture"](BytesIO(image))
        assert all(hud[k] == result["pictured_peak"][k] for k in ("score", "floor", "nutrients"))
        with Image.open(BytesIO(image)) as original:
            ax.imshow(original, interpolation="lanczos")
        date = board.replace("-", " ").capitalize()
        ax.set_title(f"{date}  ·  {hud['score']:,} points", loc="left", fontsize=13, weight="bold")
        ax.set_axis_off()
    fig.savefig(HERE / "known-boards.png", dpi=150, facecolor="white", bbox_inches="tight", pad_inches=.12)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--peaks", action="store_true", help="Draw the three original peak screenshots")
    if parser.parse_args().peaks:
        score_pictures()
    else:
        draw()
