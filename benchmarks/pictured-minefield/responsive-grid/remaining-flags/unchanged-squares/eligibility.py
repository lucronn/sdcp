"""Count byte-identical RGB tiles between adjacent distinct organizer decision pictures."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from referee import opening_bounds, rgb


def measure(camera):
    with tarfile.open(camera) as archive:
        packets = json.load(archive.extractfile("pictures.json"))
        images = {}
        for item in packets:
            key = item["image"]
            if key not in images:
                jpeg = archive.extractfile("pictures/" + key + ".jpg").read()
                assert sha256(jpeg).hexdigest() == key
                images[key] = jpeg
        xs, ys = opening_bounds(rgb(images[packets[0]["image"]]))
        rectangles = [(left, top, right, bottom)
                      for top, bottom in zip(ys, ys[1:]) for left, right in zip(xs, xs[1:])]
        assert len(rectangles) == 100
        equal = comparisons = 0
        previous_key = previous_tiles = None
        distribution = Counter()
        for packet in packets:
            key = packet["image"]
            if key == previous_key:
                continue
            with Image.open(BytesIO(images[key])) as image:
                picture = image.convert("RGB")
                current = [picture.crop(rect).tobytes() for rect in rectangles]
            if previous_tiles is not None:
                same = sum(old == new for old, new in zip(previous_tiles, current, strict=True))
                equal += same
                comparisons += len(rectangles)
                distribution[len(rectangles) - same] += 1
            previous_key, previous_tiles = key, current
    return {"decision_pictures": len(packets), "distinct_successive_transitions": sum(distribution.values()),
            "tiles_compared": comparisons, "identical_rgb_tiles": equal,
            "changed_tiles_per_transition": dict(sorted(distribution.items()))}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cameras", type=Path)
    args = cli.parse_args()
    print(json.dumps({case: measure(args.cameras / case / "trial/game.tar.gz") for case in "abcde"}, indent=2))
