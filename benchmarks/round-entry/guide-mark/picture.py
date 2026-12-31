"""Annotate the first divergent decision using the archived competition JPEG."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont


ARCHIVE = "8e05af8d6eda016b202922cf49b6a1322226b5b897bc8c892775a1ad4be10f84"
INK = "#121c29"
WHITE = "#f5f7fb"
DIM = "#aec3d4"
GOLD = "#ffd051"
CYAN = "#91e5db"


def inspect(args):
    report = json.loads((args.evidence / "after.json").read_bytes())
    assert sha256((args.build / "sdcp-contest.ipynb").read_bytes()).hexdigest() == report["player"]
    build = json.loads((args.evidence / "build.json").read_bytes())
    modules = args.build / "modules"
    assert sha256((modules / "agent.py").read_bytes()).hexdigest() == build["files"]["agent.py"]
    sys.path[:0] = [str(modules), str(args.kit)]
    import agent

    first = report["games"]["forfour"]["first"]
    path = args.benchmarks / "round-entry/opening-player/episodes/forfour/candidate.tar.xz"
    assert sha256(path.read_bytes()).hexdigest() == ARCHIVE
    with tarfile.open(path) as archive:
        index = json.load(archive.extractfile("candidate/pictures.json"))
        key, = [item["image"] for item in index if item["frame"] == first["frame"]]
        jpeg = archive.extractfile(f"pictures/{key}.jpg").read()
        assert sha256(jpeg).hexdigest() == first["jpeg"] == key
    # Observe the actual component bounds without substituting any detections.
    boxes = []
    components = agent.component_boxes

    def collect(mask):
        found = list(components(mask))
        boxes.extend(found)
        return found

    with patch.object(agent, "component_boxes", collect):
        board = agent.RingBoard.read(jpeg, tracking=True)
    x, y = board.incoming
    assert [x, y] == first["incoming"] and first["frame"] == 208
    box, = [b for b in boxes if b[0] <= x < b[2] and b[1] <= y < b[3]]
    assert box[2] - box[0] == 7 and box[3] - box[1] == 5
    assert first["previous"] == ["skip", {}] and first["current"] == ["press_key", {"key": "Space", "hold_ms": 100}]
    return Image.open(BytesIO(jpeg)).convert("RGB"), first, box


def render(args):
    photo, first, box = inspect(args)
    canvas = Image.new("RGB", (1480, 926), INK)
    draw = ImageDraw.Draw(canvas)
    fonts = args.benchmarks.parent / "site/fonts"

    def label(x, y, value, size, color=WHITE, *, bold=True):
        face = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
        font = ImageFont.truetype(str(fonts / face), size)
        assert x + font.getlength(value) <= canvas.width - 32
        draw.text((x, y), value, fill=color, font=font, anchor="lt")

    label(55, 43, "SDCP    /    FORFOUR     •     10.40 seconds", 25, CYAN)
    label(55, 95, "The five pixels that changed the next move", 55)
    label(55, 193, "What the player saw", 28)
    label(882, 193, "The incoming piece", 28)
    label(1270, 196, "16× detail", 24, DIM)
    full = photo.crop((128, 75, 512, 335)).resize((768, 520), Image.Resampling.NEAREST)
    canvas.paste(full, (56, 242))
    x, y = first["incoming"]
    cx, cy = 56 + (x - 128) * 2, 242 + (y - 75) * 2
    draw.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), outline=INK, width=4)
    draw.line((cx + 22, cy - 32, cx + 75, cy - 105, cx + 111, cy - 105), fill=INK, width=3)
    label(cx + 126, cy - 118, "Yellow moves along this line", 25, INK)

    left, top = x - 17, y - 16
    detail = photo.crop((left, top, left + 34, top + 32)).resize((544, 512), Image.Resampling.NEAREST)
    canvas.paste(detail, (880, 246))
    l, t, r, b = box
    x1, x2 = 880 + (l - left) * 16, 880 + (r - left) * 16
    y1, y2 = 246 + (t - top) * 16, 246 + (b - top) * 16
    draw.rectangle((x1, y1, x2 - 1, y2 - 1), outline=INK, width=3)
    for k in range(1, 5):
        draw.line((x1, y1 + k * 16, x2, y1 + k * 16), fill="#966711", width=1)
    draw.line((x2 + 6, y1, x2 + 21, y1, x2 + 21, y2 - 1, x2 + 6, y2 - 1), fill=INK, width=3)
    label(x2 + 33, y1 + 28, "5 px", 27, INK)
    label(963, 665, "Measured opening     7 × 5 px", 26, INK)
    label(55, 806, "Revision 66", 26, GOLD)
    label(55, 850, "Needed 5.44 pixels. Waited.", 34)
    label(786, 806, "Revision 67", 26, CYAN)
    label(786, 850, "Found the piece. Tapped for 100 ms.", 34)
    canvas.save(args.output, format="PNG")
    return dict(jpeg=first["jpeg"], frame=first["frame"], box=box, height=b-t, width=r-l,
                sha256=sha256(args.output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build", "evidence", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(render(cli.parse_args()), indent=2))
