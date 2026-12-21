"""Compare two current-picture ship centers with a separately measured native hull crop."""

import argparse
import json
import sys
import tarfile
from hashlib import sha256
from io import BytesIO
from math import ceil, dist
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageChops, ImageFilter

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(STUDY))
import playback


def density_map(module, board):
    red, green, blue = board.split()
    white = module.white_pixels(red, green, blue)
    hull = ImageChops.darker(
        module.flight_mask(ImageChops.subtract(green, red), module.GREEN_HULL),
        module.flight_mask(ImageChops.subtract(green, blue), module.GREEN_OVER_BLUE),
    )
    height = min(board.height, (36 * board.width + 1599) // 1600)
    hull.paste(0, (0, 0, board.width, height))
    return ImageChops.darker(white, hull.filter(ImageFilter.BoxBlur(2))), white


def centers(density):
    peak = density.getextrema()[1]
    if peak < 23:
        return None, None
    y, x = divmod(density.tobytes().index(peak), density.width)
    left, top = max(0, x - 4), max(0, y - 4)
    crop = density.crop(
        (left, top, min(density.width, x + 5), min(density.height, y + 5))
    )
    level = max(23, (peak + 1) // 2)
    points = [divmod(i, crop.width) for i, v in enumerate(crop.tobytes()) if v >= level]
    assert points
    cy = top + round(sum(dy for dy, dx in points) / len(points))
    cx = left + round(sum(dx for dy, dx in points) / len(points))
    return (x, y), (cx, cy)


def native_reference(module, jpeg, board, center):
    x, y = center
    left, top, right, bottom = x - 5, y - 5, x + 6, y + 6
    with Image.open(BytesIO(jpeg)) as im:
        sx, sy = im.width / board.width, im.height / board.height
        if (
            left < 0
            or top * sy <= 36
            or right > board.width
            or bottom * sy >= min(im.height, im.width * 9 / 16)
        ):
            return None
        box = tuple(
            round(v * scale)
            for v, scale in zip(
                (left, top, right, bottom), (sx, sy, sx, sy), strict=True
            )
        )
        pixels = np.asarray(im.crop(box).convert("RGB")).astype(np.int16)
    red, green, blue = pixels.transpose(2, 0, 1)
    green_support = (
        np.frombuffer(module.GREEN_HULL, dtype=np.uint8)[np.maximum(0, green - red)] > 0
    ) & (
        np.frombuffer(module.GREEN_OVER_BLUE, dtype=np.uint8)[
            np.maximum(0, green - blue)
        ]
        > 0
    )
    mask = pixels.min(axis=2) > 170
    if (
        not green_support.any()
        or not mask.any()
        or mask[0].any()
        or mask[-1].any()
        or mask[:, 0].any()
        or mask[:, -1].any()
    ):
        return None
    ys, xs = np.where(mask)
    return (
        (box[0] + float(xs.mean()) + 0.5) / sx - 0.5,
        (box[1] + float(ys.mean()) + 0.5) / sy - 0.5,
    )


def score(case, pictures, module):
    rows = list(map(json.loads, (case / "turns.jsonl").read_text().splitlines()))
    original, trial = [], []
    seen = changed = coverage_changes = 0
    for row in rows:
        jpeg = (pictures / (row["image_sha256"] + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == row["image_sha256"]
        board, _ = module.game_frame(jpeg)
        density, white = density_map(module, board)
        old, new = centers(density)
        assert old == module.player_ship(*board.split(), white)
        if module.play_button(white) is not None:
            continue
        coverage_changes += bool(old is None) != bool(new is None)
        if old is None:
            continue
        seen += 1
        changed += new != old
        ref = native_reference(module, jpeg, board, old)
        if ref is None:
            continue
        original.append(dist(old, ref))
        trial.append(dist(new, ref))

    def summarize(errors):
        return {
            "mean": mean(errors),
            "p95": sorted(errors)[ceil(0.95 * len(errors)) - 1],
        }

    a, b = summarize(original), summarize(trial)
    criteria = {
        "coverage": coverage_changes == 0,
        "sample": len(original) >= 50,
        "mean_error": b["mean"] <= 0.75 * a["mean"],
        "p95_error": b["p95"] <= a["p95"],
    }
    return {
        "turns": len(rows),
        "detected": seen,
        "changed_centers": changed,
        "coverage_changes": coverage_changes,
        "eligible": len(original),
        "installed_error": a,
        "trial_error": b,
        "criteria": criteria,
        "passed": all(criteria.values()),
    }


def measure(archive):
    frozen = json.loads((STUDY / "freeze.json").read_bytes())
    books = {
        "parent": STUDY.parent / "flood-input-recovery/startup/candidate.ipynb",
        "candidate": STUDY / "candidate.ipynb",
    }
    with TemporaryDirectory() as folder, tarfile.open(archive, "r:gz") as bundle:
        root = Path(folder)
        bundle.extractall(root, filter="data")
        case = root / "cases/holdout-b-parent"
        receipt = json.loads((case / "practice.json").read_bytes())
        assert (
            receipt["notebook_sha256"] == frozen["parent"]
            and receipt["practice_seed_salt"] == "shield-centers-holdout-b"
        )
        with playback.players(books, frozen) as modules:
            result = score(case, root / "pictures", modules["parent"])
    return dict(seed=receipt["seed"], notebook=receipt["notebook_sha256"], **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = measure(args.archive)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
    print(json.dumps(result, indent=2))
