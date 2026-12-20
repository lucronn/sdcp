"""Render the verified relay times and two original Breakout pictures."""
from io import BytesIO
import json
from pathlib import Path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
fig = plt.figure(figsize=(9.6, 5.6), facecolor="white", layout="constrained")
grid = fig.add_gridspec(2, 2, height_ratios=(1, 1.05))
fig.suptitle("The same five Breakout moves, with faster replies", fontsize=17, fontweight="bold")

for column, (host, title) in enumerate((("mac", "Mac"), ("linux", "Linux VPS"))):
    report = json.loads((HERE / host / "mouse.json").read_bytes())
    assert report["passed"]
    ax = fig.add_subplot(grid[0, column])
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
    for offset, (role, label, color) in enumerate((
        ("parent", "Previous", "#787e85"), ("candidate", "Updated", "#00787b"),
    )):
        data = report["relay"][role]
        ys = [1.18 - offset * 0.36, 0.18 - offset * 0.36]
        values = [data["median_ms"], data["p95_ms"]]
        ax.barh(ys, values, height=0.30, color=color, label=label, zorder=2)
        for y, value in zip(ys, values):
            ax.text(value+0.7, y, f"{value:.1f}", va="center", fontsize=9)
    ax.set(xlim=(0, 66), ylim=(-0.53, 1.65), yticks=(1, 0),
           yticklabels=("Median", "95th percentile"), xlabel="Gateway reply time (ms)")
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", alpha=0.15)
    if host == "mac":
        ax.legend(loc="lower right", frameon=False, fontsize=9)
with tarfile.open(HERE / "mac/mouse.tar.xz", "r:xz") as archive:
    history = json.load(archive.extractfile("pictures.json"))
    keys = {t: key for packet in history for t, key in packet["recent"]}
    for column, (t, caption) in enumerate(((20.6, "Ball returned at 20.60 s"), (26.8, "Fresh board after the clear at 26.80 s"))):
        ax = fig.add_subplot(grid[1, column])
        data = archive.extractfile("pictures/" + keys[t] + ".jpg").read()
        picture = Image.open(BytesIO(data))
        court = picture.convert("L").point(lambda value: 255 if value < 247 else 0).getbbox()
        ax.imshow(picture.crop(court))
        ax.set_title(caption, fontsize=11)
        ax.axis("off")
fig.savefig(HERE / "breakout.png", dpi=160)
