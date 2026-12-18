"""Read the pictured pickup, collection fragments and untouched second pickup."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH))
from road_pixels import race_colors, track_image, track_player

SOURCE = BENCH / "racing-reserve/races/parent"
FRAMES = tuple(range(140, 169, 4))
NEAR = (145, 50, 185, 256)
FAR = (65, 40, 88, 256)


def solid_pixels(field):
    """Independent minimum/maximum reference; ignore neighborhoods beyond the picture."""
    width, height = field.size
    core = Image.new("L", field.size)
    if min(width, height) < 5:
        return core
    interior = (2, 2, width - 2, height - 2)
    core.paste(field.filter(ImageFilter.MinFilter(5)).crop(interior), interior)
    return ImageChops.darker(field, core.filter(ImageFilter.MaxFilter(7)))


def observations():
    rows = {
        r["frame"]: r
        for r in map(
            json.loads,
            gzip.decompress((SOURCE / "turns.jsonl.gz").read_bytes()).splitlines(),
        )
    }
    readings = []
    for frame in FRAMES:
        data = (SOURCE / "opening" / f"{frame:05d}.jpg").read_bytes()
        digest = sha256(data).hexdigest()
        assert digest == rows[frame]["image_sha256"]
        colors = race_colors(track_image(data))
        x, y, fill = track_player(colors.car, colors.filled)
        raw = colors.pickups.copy()
        raw.paste(0, (x - 8, y - 8, x + 9, y + 9))
        eligible = solid_pixels(raw)
        regions = {}
        for name, box in (("collected_square", NEAR), ("other_square", FAR)):
            regions[name] = {
                label: mask.crop(box).histogram()[255]
                for label, mask in (("blue", raw), ("supported", eligible))
            }
        readings.append(
            dict(
                frame=frame,
                photo=digest,
                car=[x, y],
                filled=round(143 * fill),
                whole_mask=sha256(eligible.tobytes()).hexdigest(),
                **regions,
            )
        )
    assert all(
        r["collected_square"] == {"blue": 51, "supported": 51} for r in readings[:5]
    )
    assert [r["collected_square"]["supported"] for r in readings[-3:]] == [34, 0, 0]
    assert all(r["other_square"] == {"blue": 57, "supported": 57} for r in readings)
    return readings


if __name__ == "__main__":
    print(json.dumps(observations(), indent=2))
