"""Draw both ten-minute score histories and the original game screens."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
from PIL import Image

HERE = Path(__file__).resolve().parent
JUNCTION = run_path(str(HERE.parent.parent / "qualification/figure.py"))["show_junction"]
COLORS = {"parent": "#724b34", "candidate": "#00746d"}
ARROWS = {"ArrowUp": "↑", "ArrowLeft": "←", "ArrowDown": "↓", "ArrowRight": "→"}


def draw(*, folder=HERE, boards=(("april-11", "April 11"), ("june-08", "June 8")),
         heading="Two fresh maze boards", output="comparison.png"):
    fig, axes = plt.subplots(2, len(boards), figsize=(max(6.6, 5.4 * len(boards)), 6.4),
                            height_ratios=(1.25, 1), squeeze=False)
    left = .16 if len(boards) == 1 else .085
    fig.subplots_adjust(left=left, right=.965, top=.84, bottom=.095, hspace=.22, wspace=.23)
    fig.suptitle(heading, x=.085, y=.975, ha="left", weight="bold", fontsize=21)
    for col, (board, date) in enumerate(boards):
        card = json.loads((folder / f"{board}.json").read_bytes())
        screen, plot = axes[:, col]
        fork = card["comparison"]["first_changed_reply_on_shared_picture"]
        second = "parent" if card["first"] == "candidate" else "candidate"
        for role, title in (("parent", "Installed"), ("candidate", "Challenger")):
            with tarfile.open(folder / f"{board}-{role}.tar.xz") as archive:
                rows = list(map(json.loads, archive.extractfile("turns.jsonl")))
                practice = json.load(archive.extractfile("practice.json"))
                peak = practice["practice_score"]["picture"]
                times, highs = [0], [0]
                for row in rows:
                    score = (row.get("hud") or {}).get("score", 0)
                    if score > highs[-1]:
                        times.append(row["seconds"] / 60)
                        highs.append(score)
                assert highs[-1] == peak["score"]
                plot.step([*times, 10], [*highs, highs[-1]], where="post", color=COLORS[role],
                          linewidth=2.8 if role == "parent" else 1.9,
                          linestyle="-" if role == "parent" else "--", label=f"{title}  {highs[-1]:,}")
                if fork and role == second:
                    frame = fork["frame"]
                    pic = archive.extractfile(f"fork-{frame}.jpg").read()
                    assert sha256(pic).hexdigest() == fork["jpeg_sha256"]
                    row = next(r for r in rows if r["frame"] == frame)
                    directions = [(fork["parent_key"], COLORS["parent"]), (fork["trial_key"], COLORS["candidate"])]
                    if row.get("maze_tiles") and all(key in ARROWS for key, color in directions):
                        JUNCTION(screen, pic, row["maze_tiles"], directions)
                    else:
                        with Image.open(BytesIO(pic)) as image:
                            screen.imshow(image, interpolation="lanczos")
                    def label(key, role):
                        return ARROWS.get(key) or key or fork["actions"][role]["action"][0]
                    caption = (f"{frame / 20:g}s   ·   Installed {label(fork['parent_key'], 'selected')}   "
                               f"Challenger {label(fork['trial_key'], 'candidate')}")
                elif not fork and role == "candidate":
                    pic = archive.extractfile(peak["image"]).read()
                    assert sha256(pic).hexdigest() == peak["sha256"]
                    with Image.open(BytesIO(pic)) as image:
                        screen.imshow(image, interpolation="lanczos")
                    caption = f"Peak on floor {peak['floor']}   ·   {peak['score']:,} points"
            screen.set_axis_off()
        screen.set_title(f"{date}     {caption}", fontsize=11, pad=7)
        plot.set(xlim=(0, 10), ylim=(0, None), xlabel="Game minutes")
        if col == 0:
            plot.set_ylabel("Best score so far")
        plot.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        plot.set_xticks(range(0, 11, 2))
        plot.spines[["top", "right"]].set_visible(False)
        plot.grid(axis="y", alpha=.16)
        plot.legend(loc="upper left", frameon=False, fontsize=9)
    fig.savefig(folder / output, dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw()
