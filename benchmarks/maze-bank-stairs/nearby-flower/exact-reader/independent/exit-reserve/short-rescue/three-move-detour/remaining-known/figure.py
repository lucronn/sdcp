"""Draw the recorded score screens and how far each historical replay ran."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent


def draw():
    fig, axes = plt.subplots(2, 3, figsize=(12, 4.9), height_ratios=(3, 1.35))
    fig.subplots_adjust(left=.045, right=.98, top=.84, bottom=.10, wspace=.12, hspace=.12)
    fig.suptitle("Moves reproduced from three ten-minute maze recordings", x=.045, ha="left", weight="bold", fontsize=18)
    for i, (board, label) in enumerate((("july", "July 23"), ("november", "November 11"), ("june", "June 15"))):
        card = json.loads((HERE / f"{board}.json").read_bytes())
        replay = json.loads((HERE / f"{board}-replay.json").read_bytes())
        with tarfile.open(HERE / f"detour-{board}.tar.xz") as archive:
            practice = json.load(archive.extractfile("practice.json"))
            peak = practice["practice_score"]["picture"]
            jpeg = archive.extractfile(peak["image"]).read()
        assert sha256(jpeg).hexdigest() == peak["sha256"] and peak["score"] == card["pictured_peak"]["score"]
        screen, plot = axes[:, i]
        with Image.open(BytesIO(jpeg)) as image:
            screen.imshow(image, interpolation="lanczos")
        screen.set_title(f"{label}  ·  {peak['score']:,} points", fontsize=12, weight="bold")
        screen.set_axis_off()
        patch_label = f"After {replay['patch_bytes']:,}-byte patch"
        for y, name, title, color in ((1, "original", "Original recording", "#777b80"),
                                      (0, "recovered", patch_label, "#147466")):
            count = replay[name]["matching_turns"]
            plot.barh(y, count, height=.26, color=color)
            plot.text(0, y+.26, title, ha="left", va="bottom", fontsize=8)
            plot.text(2999, y+.26, f"{count:,} moves", ha="right", va="bottom", fontsize=8, weight="bold")
        plot.set(xlim=(0, 2999), ylim=(-.3, 1.8), yticks=[], xticks=[])
        plot.spines[:].set_visible(False)
    fig.savefig(HERE / "replays.png", dpi=140, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw()
