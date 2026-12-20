"""Photograph the first different decision and plot the actual peak of each life."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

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


if __name__ == "__main__":
    draw()
