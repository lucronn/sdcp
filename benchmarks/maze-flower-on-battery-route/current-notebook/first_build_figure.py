"""Show both original screen captures at the registered floor-49 decision time."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "maze-exits"))
from maze_pixels import counters


def draw():
    frame = 7072
    fig, panels = plt.subplots(1, 2, figsize=(10.8, 4.4), layout="constrained")
    for panel, role, label in zip(panels, ("selected", "trial"), ("Selected", "First build"), strict=True):
        with tarfile.open(HERE / "mac" / ("2026-07-23-" + role + ".tar.xz")) as tape:
            picture = tape.extractfile(f"junction-{frame}.jpg").read()
            row = next(r for line in tape.extractfile("turns.jsonl") if (r := json.loads(line))["frame"] == frame)
        assert sha256(picture).hexdigest() == row["image_sha256"]
        image = Image.open(BytesIO(picture)).convert("RGB")
        hud = counters(image)
        panel.imshow(image)
        panel.set_title(f"{label}  ·  floor {hud['floor']}  ·  {hud['score']:,} points", loc="left", fontsize=13)
        panel.set_axis_off()
    fig.suptitle("The same July board at 5:53.6", x=.01, ha="left", fontsize=19, fontweight="bold")
    fig.savefig(HERE / "first-build.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    draw()
