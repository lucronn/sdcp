"""Show the pair of observed boards nearest the median amount of refiltering."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-exact-reuse"))
from verify import changed_spans


def draw(archive):
    report = json.loads((HERE / "filter-work.json").read_bytes())
    chosen = min(report["frames"], key=lambda r: abs(r["refreshed"] - report["median_refreshed"]))
    calls = json.loads((HERE / "filter-calls.json").read_bytes())["filter_calls"]
    call = next(c for c in calls if c["current"][0] == chosen["frame"])
    (before, first), (after, second) = call["prior"], call["current"]
    pictures = {}
    with tarfile.open(archive, mode="r|xz") as source:
        for member in source:
            key = Path(member.name).stem
            if key in (first, second):
                data = source.extractfile(member).read()
                assert sha256(data).hexdigest() == key
                with Image.open(BytesIO(data)) as photo:
                    pictures[key] = photo.convert("RGB")
    tile = 1000 / 22
    left, top = (1600 - 30*tile) / 2, (1000 - 20*tile) / 2
    box = (left, top, left + 30*tile, top + 20*tile)
    boards = [pictures[key].resize((720, 480), Image.Resampling.BILINEAR, box=box) for key in (first, second)]
    spans = list(changed_spans(pictures[first], pictures[second], box))
    assert len(spans) == chosen["refreshed"]
    mask = Image.new("L", (720, 480))
    brush = ImageDraw.Draw(mask)
    for x, y in spans:
        brush.line((x, y, x+23, y), fill=200)
    boards[1] = Image.composite(Image.new("RGB", mask.size, "#ffad32"), boards[1], mask)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, board, title in zip(axes, boards, (f"Previous board · frame {before}", f"Next board · frame {after}"), strict=True):
        ax.imshow(board, interpolation="nearest")
        ax.set_title(title, loc="left", fontsize=11)
        ax.axis("off")
    fig.suptitle(f"Orange marks the {len(spans):,} of 14,400 board strips resized on this turn",
                 fontsize=14, weight="bold")
    fig.savefig(HERE / "board-regions.png", dpi=150)


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
