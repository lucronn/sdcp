"""Plot the first different move on a shared picture and the score from each opening life."""

from io import BytesIO
import json
from pathlib import Path
import tarfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from PIL import Image

HERE = Path(__file__).resolve().parent


def read(role, fork_frame, last_frame):
    study = HERE.parent if role == "selected" else HERE
    path = study / "mac" / ("2026-07-23-" + role + ".tar.xz")
    with tarfile.open(path) as archive:
        image = Image.open(
            BytesIO(archive.extractfile(f"junction-{fork_frame}.jpg").read())
        ).convert("RGB")
        turns = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
    points = [
        (r["seconds"], r["hud"]["score"])
        for r in turns
        if r["frame"] <= last_frame and r.get("hud")
    ]
    return image, points


def draw():
    maze = json.loads((HERE / "results.json").read_bytes())["maze"]
    fork = maze["first_different_choice"]
    palette = ("#9e422d", "#066854")
    labels = ("Selected", "Corrected")
    fig = plt.figure(figsize=(11.2, 5.6), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=(1, 0.10), width_ratios=(0.9, 1.45))
    scene, plot = fig.add_subplot(grid[0, 0]), fig.add_subplot(grid[0, 1])
    data = []
    for role, record_name in (("selected", "selected"), ("trial", "candidate")):
        data.append(
            read(
                role,
                fork["frame"],
                (maze[record_name]["first_depletion"] or {"frame": 11996})["frame"],
            )
        )
    assert data[0][0].tobytes() == data[1][0].tobytes()
    picture = data[0][0]
    width, height = picture.size
    tile = min(height / 22, width / 30)
    at = fork["selected"]["before"]["position"]
    # Center a crop on the player, preserving the original pixels and tile geometry.
    x = (width - 30 * tile) / 2 + (at[0] + 0.5) * tile
    y = (height - 20 * tile) / 2 + (at[1] + 0.5) * tile
    x0, y0 = round(x - 3.2 * tile), max(0, round(y - 1.7 * tile))
    scene.imshow(picture.crop((x0, y0, round(x + 3.2 * tile), round(y + 4.5 * tile))))
    for i, name in enumerate(("selected", "candidate")):
        end = fork[name]["next_observed_position"]
        dx, dy = end[0] - at[0], end[1] - at[1]
        scene.annotate(
            "",
            xy=(x - x0 + dx * tile, y - y0 + dy * tile),
            xytext=(x - x0 + dx * tile * 0.28, y - y0 + dy * tile * 0.28),
            arrowprops=dict(arrowstyle="-|>", lw=3, color=("#ff9679", "#65f9cb")[i]),
        )
    scene.set_axis_off()
    scene.set_title(
        f"Floor {fork['selected']['before']['hud']['floor']} · {fork['selected']['before']['hud']['battery']} charge left",
        loc="left",
        fontweight="bold",
    )
    plot.axvline(fork["seconds"], color="#686868", lw=1.2, ls=":")
    for i, name in enumerate(("selected", "candidate")):
        record = maze[name]
        series = data[i][1]
        # Include the approach to the junction, then follow each life until depletion.
        series = [(t, v) for t, v in series if t >= fork["seconds"] - 32]
        xs, ys = zip(*series)
        plot.step(
            xs,
            ys,
            where="post",
            lw=3.5 - i,
            ls=("--", "-")[i],
            color=palette[i],
            label=f"{labels[i]} went {fork[name]['before']['key'].removeprefix('Arrow').lower()} · {record['peak']['score']:,}",
        )
        plot.scatter(xs[-1], ys[-1], s=32, color=palette[i])
    plot.xaxis.set_major_formatter(
        FuncFormatter(lambda n, pos: f"{int(n) // 60}:{int(n) % 60:02}")
    )
    plot.set_xlabel("Game clock (minutes:seconds)")
    plot.set_ylabel("Points on screen")
    plot.set_title(
        "Score until each player ran out of charge", loc="left", fontweight="bold"
    )
    plot.spines[["top", "right"]].set_visible(False)
    plot.grid(axis="y", alpha=0.22)
    plot.legend(loc="lower right", frameon=False)
    foot = fig.add_subplot(grid[1, :])
    foot.set_axis_off()
    foot.text(
        0,
        0.5,
        "The arrows mark the first different move on the same picture. Both notebooks played the July 23 board for ten minutes.",
        fontsize=10,
        color="#454545",
    )
    fig.suptitle(
        f"One turn on floor {fork['selected']['before']['hud']['floor']} took the maze player to floor {maze['candidate']['peak']['floor']}",
        fontsize=21,
        fontweight="bold",
        x=0.02,
        ha="left",
    )
    fig.savefig(HERE / "maze-comparison.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    draw()
