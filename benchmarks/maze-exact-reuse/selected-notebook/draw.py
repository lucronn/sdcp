"""Draw the original frame and the median CPU time measured across nine paired replays."""

import tarfile
from hashlib import sha256
from io import BytesIO

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from check import HERE, PREVIOUS, read, replay
from PIL import Image


def draw():
    ids = read(HERE / "identity.json")
    stats = {host: replay(host, ids) for host in ("mac", "linux")}
    turn = read(PREVIOUS / "linux-installation.json")["turns"][15]
    with tarfile.open(PREVIOUS / "linux-maze-opening.tar.gz") as tape:
        [frame] = [
            m
            for m in tape.getmembers()
            if int(m.name.rsplit("/", 1)[-1].split(".")[0]) == turn["frame"]
        ]
        data = tape.extractfile(frame).read()
    assert sha256(data).hexdigest() == turn["image_sha256"]
    with Image.open(BytesIO(data)) as im:
        image = im.convert("RGB")
    fig = plt.figure(figsize=(10.8, 6), facecolor="#f7f5ef")
    fig.text(
        0.045,
        0.91,
        "CPU time for the same 16 maze decisions",
        weight="bold",
        fontsize=22,
        color="#192e31",
    )
    fig.text(
        0.046,
        0.84,
        "Each notebook chose the same move on every pictured turn.",
        fontsize=12,
        color="#35474b",
    )
    left = fig.add_axes([0.045, 0.30, 0.45, 0.45])
    left.imshow(image)
    left.set_axis_off()
    fig.text(
        0.045,
        0.265,
        "Last observed frame  ·  3.2 seconds  ·  Up arrow",
        fontsize=10,
        color="#435454",
    )
    ax = fig.add_axes([0.61, 0.32, 0.31, 0.42], facecolor=fig.get_facecolor())
    for i, (host, display) in enumerate((("mac", "Mac"), ("linux", "VPS"))):
        y = 2 - 2 * i
        ax.text(0, y + 0.51, display, fontsize=13, weight="bold", color="#203839")
        for offset, (mode, color) in enumerate(
            (("parent", "#95a0a0"), ("candidate", "#167866"))
        ):
            value = stats[host][mode]["total_cpu_ms"]
            ax.barh(y - 0.45 * offset, value, height=0.32, color=color)
            ax.text(
                value + 4,
                y - 0.45 * offset,
                f"{value:.0f} ms",
                va="center",
                fontsize=11,
                color="#172f31",
            )
    ax.set_xlim(0, 345)
    ax.set_ylim(-0.87, 2.95)
    ax.set_axis_off()
    for x, mode, color in (
        (0.61, "Selected notebook", "#95a0a0"),
        (0.61, "Filter candidate", "#167866"),
    ):
        y = 0.275 if mode.startswith("Selected") else 0.23
        fig.text(x, y, "■", color=color, fontsize=12)
        fig.text(x + 0.024, y, mode, color="#35474b", fontsize=10)
    fig.text(
        0.045,
        0.115,
        "Median total calling-thread CPU across nine paired replays on each host.",
        fontsize=10,
        color="#435454",
    )
    fig.text(
        0.045,
        0.072,
        "The full agent decoded each original JPEG, read the board and chose a move.",
        fontsize=10,
        color="#435454",
    )
    fig.savefig(HERE / "opening-cpu.png", dpi=145, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    draw()
