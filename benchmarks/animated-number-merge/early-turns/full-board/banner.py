"""Read the two end messages from game pixels using eight previously reviewed finishes."""

import json
import tarfile
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# The centered message in the fixed 840 by 850 viewport.
MESSAGE_BOX = (260, 499, 580, 550)


def edge_samples(images, foreground):
    masks = [
        np.max(
            abs(np.asarray(im.crop(MESSAGE_BOX), dtype=np.int16) - foreground), axis=2
        )
        < 16
        for im in images
    ]
    # Tile positions differ between finishes. The fully painted lettering is shared.
    letters = np.logical_and.reduce(masks)
    inner, outer = [], []
    for y, x in zip(*np.nonzero(letters)):
        for dy, dx in ((3, 0), (-3, 0), (0, 3), (0, -3)):
            yy, xx = y + dy, x + dx
            if (
                0 <= yy < letters.shape[0]
                and 0 <= xx < letters.shape[1]
                and not any(mask[yy, xx] for mask in masks)
            ):
                inner.append((y, x))
                outer.append((yy, xx))
    inside, outside = np.asarray(inner), np.asarray(outer)
    assert len(inside) > 400
    return inside, outside


def examples():
    records = []
    with tarfile.open(HERE.parents[1] / "earlier-games.tar.xz") as source:
        results = json.load(source.extractfile("pictured.json"))
        for r in results:
            suffix = "a" if r["seed"] in (1904815529, 1534061337) else "b"
            raw = source.extractfile(
                f"{r['host']}-{r['arm']}-{suffix}/result.jpg"
            ).read()
            with Image.open(BytesIO(raw)) as photo:
                assert photo.size == (840, 850)
                records.append(("win" if r["won"] else "loss", photo.convert("RGB")))
    return records


def models(records=None):
    if records is None:
        records = examples()
    return {
        kind: edge_samples([im for outcome, im in records if outcome == kind], rgb)
        for kind, rgb in (("win", (249, 246, 242)), ("loss", (119, 110, 101)))
    }


def label(image, letters):
    light = np.asarray(image.crop(MESSAGE_BOX).convert("L"), dtype=np.int16)
    for kind, (inside, outside) in letters.items():
        differences = (
            light[inside[:, 0], inside[:, 1]] - light[outside[:, 0], outside[:, 1]]
        )
        if kind == "loss":
            differences = -differences
        # Demand edges with the correct polarity across the entire phrase.
        if np.mean(differences >= 5) >= 0.60 and np.median(differences) >= 8:
            return kind
    return None


if __name__ == "__main__":
    archived = examples()
    for i, (expected, photo) in enumerate(archived):
        assert label(photo, models(archived[:i] + archived[i + 1 :])) == expected
    print(
        "Read all eight archived finishes with each test photo excluded from the lettering model."
    )
