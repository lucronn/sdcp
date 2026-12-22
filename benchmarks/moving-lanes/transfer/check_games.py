"""Re-read both crossing games and compare traffic in their original opening cameras."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transfer_score import score

TURNING = "d531d9c92b7bba208bc76f9dc52e7ea7d2c8e8ba6bd8f0b9d1bdf97e2151d222"
CASES = (
    "painted-3-dec",
    "painted-4-dec",
    "painted-5-dec",
    "painted-6-dec",
    "painted-6-mar",
    "frozen-mar",
)
BOOKS = (
    "painted-3.ipynb",
    "painted-4.ipynb",
    "painted-5.ipynb",
    "painted-6.ipynb",
    "painted-6.ipynb",
    "crossing-2.ipynb",
)


def opening_traffic(first, second):
    def roads(root):
        packets = json.loads((root / "pictures.json").read_bytes())
        ticks = {round(sec * 20): key for p in packets for sec, key in p["recent"]}
        result = {}
        for frame in (1, 2, 3, 4):
            # Prior to either player's first control. These four horizontal road centers
            # are part of the external referee and never reach the participant.
            data = (root / "pictures" / (ticks[frame] + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == ticks[frame]
            with Image.open(BytesIO(data)) as jpeg:
                raw = np.asarray(jpeg.convert("RGB"), dtype=np.int16)
            result[frame] = raw[[385, 435, 485, 535], 12:852]
        return result

    a, b = roads(first), roads(second)
    samples = [(np.abs(a[i] - b[i]).max(axis=2) > 40).sum(axis=1).tolist() for i in a]
    return dict(
        frames=list(a),
        pixels_per_lane_per_frame=840,
        differing_by_more_than_40_rgb_levels=samples,
    )


def verify(root):
    turning = Path(__file__).with_name("turning-on-the-bank.jpg").read_bytes()
    assert sha256(turning).hexdigest() == TURNING
    games = {}
    for case, book in zip(CASES, BOOKS, strict=True):
        notebook = sha256((root / "notebooks" / book).read_bytes()).hexdigest()
        games[case] = score(root / case, notebook, turning)
    assert games["painted-6-mar"]["opening"] == games["frozen-mar"]["opening"]
    assert games["painted-6-mar"]["seed"] == games["frozen-mar"]["seed"]
    return dict(
        turning_camera=TURNING,
        games=games,
        opening_traffic=opening_traffic(root / "painted-4-dec", root / "painted-6-mar"),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    actual = verify(args.root)
    if args.check:
        if actual != json.loads(args.check.read_bytes()):
            raise SystemExit("Recorded scorecards differ")
        print("Reproduced all six game scorecards and compared the opening traffic.")
    else:
        print(json.dumps(actual, indent=2))
