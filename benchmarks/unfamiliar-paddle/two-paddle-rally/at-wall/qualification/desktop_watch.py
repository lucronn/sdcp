"""Apply the desktop watch to every region of the same grid at three fixed game times."""
import argparse
import asyncio
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

WATCH = Path(__file__).resolve().parents[4] / "desktop-demos/selected-pixel-return"
sys.path.insert(0, str(WATCH))
from practice_camera import evaluate, history, pictures


async def survey(camera):
    timeline = history(camera)
    run = sha256((camera / "pictures.json").read_bytes()).hexdigest()[:32]
    records = []
    for first in (1, 401, 801):
        frames = pictures(camera, timeline, first, first + 40)
        width, height = frames[0][2].size
        for row in range(6):
            for col in range(8):
                x, y = col * width // 8, row * height // 6
                right, bottom = (col + 1) * width // 8, (row + 1) * height // 6
                records.append(await evaluate(frames, (x, y, right-x, bottom-y), run))
    missed = [r for r in records if r["endpoints_equal"] and r["status"] == "returned"]
    return dict(camera=run, windows=[1, 401, 801], grid=[8, 6], counts=dict(Counter(r["status"] for r in records)),
                missed_by_endpoints=len(missed), image_bytes=sum(r["image_bytes"] for r in records), selections=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("sdcp", "camera", "output"):
        parser.add_argument(option, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.sdcp.resolve()))
    result = asyncio.run(survey(args.camera))
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print({k:v for k,v in result.items() if k != "selections"})
