"""Place the original game crops at the same scale to show when Stone is readable again."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "full-battles"


def figure():
    results = json.loads((HERE / "results.json").read_bytes())["mac"]
    old = json.loads((PREVIOUS / "visibility.json").read_bytes())
    event = results["recoveries"][0]
    assert event["frame"] == results["comparison"]["first_difference"]["frame"]
    old_read = old["samples"][-1]
    new_read = event["first_matching_read"]
    first = event["seconds"]
    rows = [
        (
            HERE,
            event["source"],
            f"Both players at {first:g} s",
            "The building offer covers Stone.",
        ),
        (
            HERE,
            new_read["source"],
            f"Pointer moved  ·  {new_read['seconds']:g} s",
            f"{new_read['balances'][2]} stone visible after {new_read['seconds'] - first:.1f} game seconds",
        ),
        (
            PREVIOUS,
            old_read["image"],
            f"Pointer stayed  ·  {old_read['seconds']:g} s",
            f"Stone visible after {old_read['seconds'] - first:.1f} game seconds",
        ),
    ]
    fig, axes = plt.subplots(3, 1, figsize=(8, 5.4), layout="constrained")
    fig.suptitle(
        "Cavebots  /  Reading the counter again", fontsize=19, ha="left", x=0.02
    )
    for ax, (folder, key, title, caption) in zip(axes, rows, strict=True):
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        with Image.open(BytesIO(raw)) as im:
            board = im.convert("RGB").resize((960, 540), Image.Resampling.LANCZOS)
        ax.imshow(
            board.crop((322, 452, 820, 532)), interpolation="nearest", aspect="equal"
        )
        ax.axis("off")
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=5)
        ax.set_title(caption, loc="right", fontsize=9.5, pad=5)
    fig.savefig(HERE / "recovery.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    figure()
