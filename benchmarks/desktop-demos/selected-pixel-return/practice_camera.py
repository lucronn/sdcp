"""Replay a chosen area of an organizer camera through the SDCP desktop return watch."""
import argparse
import asyncio
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image
from verify import exercise


def history(folder):
    """Recover the 20 Hz picture timeline, retaining missing observations as gaps."""
    timeline = {}
    for packet in json.loads((folder / "pictures.json").read_bytes()):
        if not packet["recent"]:
            raise ValueError("A decision has no recent pictures")
        last_seconds, last_key = packet["recent"][-1]
        if abs(last_seconds * 20 - packet["frame"]) > 1e-5 or last_key != packet["image"]:
            raise ValueError("Decision and camera frames disagree")
        for seconds, key in packet["recent"]:
            tick = round(seconds * 20)
            if abs(seconds * 20 - tick) > 1e-5 or timeline.setdefault(tick, key) != key:
                raise ValueError("Conflicting or off-grid camera samples")
    return timeline


def pictures(folder, timeline, first, last):
    if not 0 < first < last <= first + 40:
        raise ValueError("Choose a positive frame interval of at most two seconds")
    frames = []
    decoded = {}
    for tick in range(first, last + 1):
        if tick not in timeline:
            raise ValueError(f"Missing camera frame {tick}")
        key = timeline[tick]
        if key not in decoded:
            if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
                raise ValueError("Invalid picture digest")
            data = (folder / "pictures" / (key + ".jpg")).read_bytes()
            if sha256(data).hexdigest() != key:
                raise ValueError(f"Picture differs at frame {tick}")
            with Image.open(BytesIO(data)) as image:
                decoded[key] = image.convert("RGB")
        frames.append((tick, tick * 50_000_000, decoded[key]))
    if len({image.size for _, _, image in frames}) != 1:
        raise ValueError("Camera changed size during the interval")
    return frames


async def evaluate(frames, box, run):
    x, y, width, height = box
    cols, rows = frames[0][2].size
    if not (0 < width <= 256 and 0 < height <= 256 and
            0 <= x <= cols - width and 0 <= y <= rows - height):
        raise ValueError("Select a visible area of at most 256 by 256 native pixels")
    xyxy = x, y, x + width, y + height
    crops = [(i, ns, image.crop(xyxy).convert("RGBA")) for i, ns, image in frames]
    result = await exercise(crops, run)
    return {"bounds": list(box), **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdcp", type=Path, help="SDCP development checkout")
    parser.add_argument("camera", type=Path, help="Practice recording containing pictures.json")
    parser.add_argument("--frames", type=int, nargs=2, required=True, metavar=("FIRST", "LAST"))
    parser.add_argument("--bounds", type=int, nargs=4, required=True, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    args = parser.parse_args()
    sys.path.insert(0, str(args.sdcp.resolve()))
    try:
        frames = pictures(args.camera, history(args.camera), *args.frames)
        run = sha256((args.camera / "pictures.json").read_bytes()).hexdigest()[:32]
        result = asyncio.run(evaluate(frames, args.bounds, run))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
