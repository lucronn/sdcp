"""Recompute the sampled colors for the accepted 18th move from its original JPEG."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from PIL import Image


def measure(folder, box):
    folder = Path(folder)
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    actions = {row["frame"]: row for row in turns}
    assert actions[340]["tool"] == "click" and actions[344]["previous"]["ok"]
    assert actions[344]["previous"]["tool"] == "click"
    assert actions[348]["tool"] == "skip"
    digest = actions[348]["image_sha256"]
    path = folder / "pictures" / (digest + ".jpg")
    assert sha256(path.read_bytes()).hexdigest() == digest
    with Image.open(path) as source:
        assert source.size == (640, 400)
        source.draft("RGB", (512, 320))
        image = source.convert("RGB").resize((512, 320), Image.Resampling.BILINEAR)
    # The box recorded during the replay is expressed in the player's 512-pixel view.
    x, y, w, h = box

    def pixel(col, row, dx, dy):
        return [int(x + (col + .5 + dx) * w / 8), int(y + (row + .5 + dy) * h / 8)]

    surface = [image.getpixel(tuple(pixel(col, row, dx, dy)))
               for row in range(8) for col in range(8)
               for dx in (-.36, .36) for dy in (-.36, .36)]
    background = [median(channel) for channel in zip(*surface)]
    center = pixel(7, 1, 0, 0)
    expected = dict(x=round((x + 7.5 * w / 8) * 640 / 512), y=round((y + 1.5 * h / 8) * 400 / 320))
    assert actions[340]["params"] == expected
    marker = list(image.getpixel(tuple(center)))

    def distance(rgb, other):
        return max(abs(a - b) for a, b in zip(rgb, other))

    samples = []
    for a, b in ((.24, .17), (.29, .205)):
        for dx, dy in ((-a, 0), (a, 0), (0, -a), (0, a), (-b, -b), (-b, b), (b, -b), (b, b)):
            point = pixel(7, 1, dx, dy)
            rgb = list(image.getpixel(tuple(point)))
            dark = max(rgb) < 105 and max(rgb) - min(rgb) < 54
            contrast = distance(rgb, background)
            accepted = dark and contrast >= 58 and distance(rgb, marker) >= 58
            samples.append(dict(point=point, rgb=rgb, dark=dark, contrast=contrast, accepted=accepted))
    return dict(frame=348, source=digest, square="h2", box=box, center=center,
                marker=marker, background=background, minimum=58, samples=samples)
