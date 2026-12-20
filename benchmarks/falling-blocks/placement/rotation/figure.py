"""Draw the verified row milestones and the four original pictures of the bar."""

import json
import tarfile
from io import BytesIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from PIL import Image

HERE = Path(__file__).resolve().parent


def draw(folder=HERE):
    check = json.loads((folder / "results.json").read_text())
    colors = {"previous": "#944521", "rotation": "#00675f"}
    labels = {"previous": "Previous player", "rotation": "Wait for rotation"}
    fig = plt.figure(figsize=(10.4, 6.4), layout="constrained")
    blocks = fig.add_gridspec(2, 1, height_ratios=(1.6, 1))
    top = blocks[0].subgridspec(1, 2)
    highest = max(
        max(g["rows"] for g in pair.values()) for pair in check["games"].values()
    )
    for col, (key, title) in enumerate(
        (("repeat", "Repeat board"), ("fresh", "Fresh board"))
    ):
        axis = fig.add_subplot(top[col])
        for role, g in check["games"][key].items():
            times, rows = [0], [0]
            for event in g["clears"]:
                times.append(event["frame"] / 1200)
                rows.append(rows[-1] + len(event["rows"]))
            end = g["game_over"]["frame"] / 1200 if g["game_over"] else 10
            times.append(end)
            rows.append(rows[-1])
            axis.step(
                times,
                rows,
                where="post",
                lw=2.3,
                color=colors[role],
                label=labels[role],
            )
            axis.scatter(
                [end],
                [rows[-1]],
                marker="X" if g["game_over"] else "o",
                s=45,
                color=colors[role],
                edgecolor="white",
                zorder=3,
            )
        axis.set(
            title=title,
            xlim=(-0.06, 10.15),
            ylim=(-1, highest + 2),
            xlabel="Game minutes",
        )
        axis.set_xticks([0, 2, 4, 6, 8, 10])
        axis.yaxis.set_major_locator(MaxNLocator(5, integer=True))
        axis.grid(axis="y", alpha=0.2)
        axis.spines[["top", "right"]].set_visible(False)
        if col == 0:
            axis.set_ylabel("Rows verified from pictures")
            axis.legend(loc="upper left", frameon=False)
    bottom = blocks[1].subgridspec(1, 4)
    original = {e["frame"]: e for e in check["original_bar"]}
    with tarfile.open(folder.parent / "endurance/trial-long.tar.xz") as tape:
        for i, (frame, title) in enumerate(
            (
                (8212, "Rotate requested"),
                (8216, "Rotate requested again"),
                (8217, "Bar turns vertical"),
                (8221, "Bar turns horizontal"),
            )
        ):
            raw = tape.extractfile(
                "pictures/" + original[frame]["picture"] + ".jpg"
            ).read()
            with Image.open(BytesIO(raw)) as picture:
                crop = picture.crop((286, 46, 610, 194))
            ax = fig.add_subplot(bottom[i])
            ax.imshow(crop, interpolation="nearest")
            ax.set_title(title, fontsize=10)
            minutes, seconds = divmod(frame / 20, 60)
            ax.set_xlabel(f"{int(minutes)}:{seconds:05.2f}", fontsize=9)
            ax.set_xticks([])
            ax.set_yticks([])
            for side in ax.spines.values():
                side.set_visible(False)
    fig.suptitle(
        "Rows cleared after waiting for a block to turn",
        fontsize=16,
        fontweight="bold",
    )
    fig.savefig(folder / "rows-and-rotation.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    draw()
