"""Read the two printed score boxes in the recorded 840 × 850 game, outside the player."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# Transcribed from the published score strips. Both counters show these numbers.
LABELS = {
    4: "0",
    204: "124",
    444: "364",
    484: "380",
    604: "492",
    644: "508",
    1244: "1748",
}


def runs(indices):
    return [
        group
        for group in np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1)
        if len(group)
    ]


def glyphs(strip):
    if strip.size != (840, 59):
        raise ValueError("Unexpected score strip dimensions")
    pixels = np.asarray(strip.convert("RGB"))
    background = np.max(abs(pixels[6].astype(int) - [187, 173, 160]), axis=1) < 12
    panels = [
        g for g in runs(np.flatnonzero(background)) if g[0] > 350 and len(g) >= 25
    ]
    if len(panels) != 2:
        return []
    return [
        panel_glyphs(pixels[29:54, g[0] + 4 : g[-1] - 3].min(axis=2) > 218)
        for g in panels
    ]


def panel_glyphs(ink):
    chars = []
    for cols in runs(np.flatnonzero(ink.any(axis=0))):
        digit = ink[:, cols[0] : cols[-1] + 1]
        ys = np.flatnonzero(digit.any(axis=1))
        if not (6 <= len(cols) <= 18 and 14 <= ys[-1] - ys[0] + 1 <= 22):
            return []
        digit = digit[ys[0] : ys[-1] + 1]
        normalized = Image.fromarray(np.uint8(digit) * 255).resize(
            (16, 22), Image.Resampling.BILINEAR
        )
        chars.append(np.asarray(normalized) >= 128)
    return chars


def templates():
    models = {str(i): [] for i in range(10)}
    for f, text in LABELS.items():
        with Image.open(HERE / "score-strips" / f"{f}.png") as sample:
            panels = glyphs(sample)
        assert len(panels) == 2
        for panel in panels:
            for digit, mask in zip(text, panel, strict=True):
                models[digit].append(mask)
    assert all(models.values())
    return models


def read_digits(panel, models):
    digits = []
    for mask in panel:
        distances = sorted(
            (
                min(
                    np.count_nonzero(mask ^ m) / np.count_nonzero(mask | m)
                    for m in masks
                ),
                value,
            )
            for value, masks in models.items()
        )
        if distances[0][0] > 0.20 or distances[1][0] - distances[0][0] < 0.045:
            return None
        digits.append(distances[0][1])
    if not digits:
        return None
    return int("".join(digits))


def panel_readings(strip, models):
    return [read_digits(panel, models) for panel in glyphs(strip)]


def reading(strip, models):
    result = panel_readings(strip, models)
    return result[0] if len(result) == 2 and result[0] == result[1] else None


def game(run, models):
    rows = [
        json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()
    ]
    seen = {}
    strip_readings = {}
    first = {}
    known = 0
    previous = None
    decreases = []
    for row in rows:
        key = row["image_sha256"]
        if key not in seen:
            with Image.open(run / "pictures" / (key + ".jpg")) as im:
                assert im.size == (840, 850)
                strip = im.crop((0, 86, 840, 145))
            pixels = strip.tobytes()
            if pixels not in strip_readings:
                strip_readings[pixels] = reading(strip, models)
            seen[key] = strip_readings[pixels]
        value = seen[key]
        if value is not None:
            known += 1
            if previous is not None and value < previous:
                decreases.append([row["frame"], previous, value])
            previous = value
            for level in (1000, 1872, 2000, 4000, 8000, 16000):
                if value >= level:
                    first.setdefault(level, {"frame": row["frame"], "score": value})
    return {
        "agreeing_score_and_best": known,
        "decisions": len(rows),
        "first_observed_at_or_above": first,
        "decreases": decreases,
        "final": seen[rows[-1]["image_sha256"]],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, nargs="?")
    parser.add_argument("--finish", type=Path)
    args = parser.parse_args()
    models = templates()
    if args.finish:
        with Image.open(args.finish) as im:
            print(reading(im.crop((0, 86, 840, 145)), models))
    else:
        print(json.dumps(game(args.run, models), indent=2))
