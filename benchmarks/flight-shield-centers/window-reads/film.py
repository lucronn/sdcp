"""Render a real shield appearing in the Mac flight, followed by both CPU measurements."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from movie import GOLD, GREY, LIME, label, page


def flight(jpg, row):
    card, draw = page("Two readers. The same shield.")
    detected = [99, 20] in row["centers"]
    with Image.open(BytesIO(jpg)) as im:
        arena = im.crop((0, 0, im.width, im.width * 9 // 16))
        card.paste(arena.resize((736, 414), Image.Resampling.LANCZOS), (48, 212))
        x, y = (99.5 * im.width / 200, 20.5 * im.width / 200)
        region = (round(x - 60), round(y - 40), round(x + 60), round(y + 40))
        detail = im.crop(region).resize((336, 224), Image.Resampling.NEAREST)
        card.paste(detail, (844, 236))
        x0, y0, x1, y1 = [round(v * 736 / im.width) for v in region]
        draw.rectangle((48 + x0, 212 + y0, 48 + x1, 212 + y1), outline=GOLD, width=3)
    label(draw, (48, 180), f"Recorded game   /   {row['seconds']:.1f} s", 23, GREY)
    label(draw, (844, 193), "Marked area, enlarged", 25, GOLD)
    text = "Found" if detected else "Absent"
    for y, name in ((500, "Installed reader"), (567, "Direct reader")):
        label(draw, (844, y), name, 23, GREY)
        label(draw, (1070, y), text, 28, LIME if detected else GREY, bold=True)
    label(
        draw,
        (48, 661),
        "The new reader tests the original color pixels where the icon appears.",
        26,
    )
    return card


def measured():
    data = json.loads((HERE / "crop-counts.json").read_bytes())
    card, draw = page("Checking the same pixels directly")
    label(
        draw,
        (48, 194),
        f"Shield-check crops on {data['playfield_turns']} Mac game frames",
        28,
        GREY,
    )
    label(
        draw,
        (48, 239),
        f"{data['installed_crops']:,}  →  {data['direct_crops']}",
        64,
        LIME,
        bold=True,
    )
    for x, title in (
        (48, "Host"),
        (321, "Shield check"),
        (755, "Full picture decision"),
    ):
        label(draw, (x, 370), title, 28, GREY)
    for name, y in (("mac", 430), ("linux", 512)):
        result = json.loads((HERE / f"{name}-timing.json").read_bytes())
        label(draw, (48, y), "Mac" if name == "mac" else "Debian", 40, bold=True)
        for x, key in ((321, "shields"), (755, "choose")):
            value = result["timing"][key]["median_paired_reduction"]
            label(draw, (x, y), f"{value:.1%} less CPU", 38, bold=True)
    label(
        draw,
        (48, 660),
        "Same decisions on all 898 recorded turns. Full decision includes JPEG decoding.",
        25,
        GREY,
    )
    return card


def render(archive, output):
    counts = json.loads((HERE / "crop-counts.json").read_bytes())
    with TemporaryDirectory() as directory, tarfile.open(archive, "r:gz") as bundle:
        root = Path(directory)
        bundle.extractall(root, filter="data")
        turns = {
            r["seconds"]: r
            for r in map(
                json.loads,
                (root / "cases/navigation-h-parent/turns.jsonl")
                .read_text()
                .splitlines(),
            )
        }
        frames = []
        for i, row in enumerate(counts["film_readings"]):
            key = turns[row["seconds"]]["image_sha256"]
            jpg = (root / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(jpg).hexdigest() == key
            source = root / f"flight-{i}.png"
            flight(jpg, row).save(source)
            frames.extend([source] * (11 if row["seconds"] == 20.6 else 1))
        final = root / "measured.png"
        measured().save(final)
        frames.extend([final] * 25)
        for i, frame in enumerate(frames):
            (root / f"{i:03}.png").hardlink_to(frame)
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-framerate",
                "5",
                "-i",
                str(root / "%03d.png"),
                "-vf",
                "fps=25",
                "-c:v",
                "libx264",
                "-crf",
                "19",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(output),
            ],
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.archive, args.output)
