"""Show the delivered pictures on each side of two archived decision gaps."""
from io import BytesIO
from pathlib import Path
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from replay import source

HERE = Path(__file__).resolve().parent


def render():
    fig = plt.figure(figsize=(10.4, 6.4), facecolor="white", layout="constrained")
    blocks = fig.subfigures(2, 1, hspace=0.05)
    with tarfile.open(HERE / "source-turns.tar.xz") as tape:
        for block, host, title in zip(blocks, ("linux", "mac"), ("Blarglike", "Cavebots"), strict=True):
            origin, rows, pictures = source(tape, host)
            receipt = origin["grid_receipt"]
            missing = list(range(rows[0]["frame"] + rows[0]["grid_frames"],
                                 rows[1]["frame"], rows[0]["grid_frames"]))
            assert len(missing) == receipt["already_rendered"] + receipt["wall_clock_only"]
            block.suptitle(f"{title}   ·   {origin['day']}", x=0.02, ha="left",
                           fontsize=13, fontweight="bold", color="#212e39")
            left, middle, right = block.subplots(1, 3, width_ratios=(1, 0.48, 1))
            for ax, row, image in zip((left, right), rows, pictures, strict=True):
                with Image.open(BytesIO(image)) as pic:
                    ax.imshow(pic)
                ax.set_title(f"Delivered frame {row['frame']}", fontsize=11)
                ax.axis("off")
            middle.axis("off")
            reason = ("Already rendered" if receipt["already_rendered"] else "Counted by wall time")
            middle.text(0.5, 0.61, ", ".join(map(str, missing)), ha="center", va="center",
                        fontsize=16, fontweight="bold", color="#8a3417")
            middle.text(0.5, 0.46, "No picture delivered", ha="center", fontsize=10)
            middle.text(0.5, 0.35, reason, ha="center", fontsize=9, color="#50565d")
    fig.savefig(HERE / "delivered-pictures.jpg", dpi=140, pil_kwargs={"quality": 88})
    plt.close(fig)


if __name__ == "__main__":
    render()
