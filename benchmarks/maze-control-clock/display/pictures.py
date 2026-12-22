"""Compare decoded pixels and independently read the visible maze counters in matched decision pictures."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageChops


def compare_pictures(root, source):
    sys.path.insert(0, str(source))
    from dungeon_movement import pictured_hud

    totals = []
    for pair in (1, 2):
        rows = [
            json.loads((root / f"{mode}-{pair}/turns.json").read_bytes())
            for mode in ("headless", "xvfb")
        ]
        # Pair by organizer frame number, including on a partial or divergent run.
        right = {r["frame"]: r for r in rows[1]}
        exact = samples = total_pixels = different = both_readable = same_hud = 0
        for a in rows[0]:
            b = right.get(a["frame"])
            if b is None:
                continue
            files = [root / "pictures" / (r["image"] + ".jpg") for r in (a, b)]
            values = [pictured_hud(file.read_bytes()) for file in files]
            if all(values):
                both_readable += 1
                same_hud += values[0] == values[1]
            for (t, k), (other_t, other_k) in zip(
                a["recent"], b["recent"], strict=True
            ):
                assert t == other_t
                files = [root / "pictures" / (key + ".jpg") for key in (k, other_k)]
                with Image.open(files[0]) as left, Image.open(files[1]) as other:
                    assert left.size == other.size
                    total_pixels += left.width * left.height
                    samples += 1
                    if k == other_k:
                        exact += 1
                        continue
                    red, green, blue = ImageChops.difference(
                        left.convert("RGB"), other.convert("RGB")
                    ).split()
                    histogram = ImageChops.lighter(
                        red, ImageChops.lighter(green, blue)
                    ).histogram()
                    exact += histogram[0] == left.width * left.height
                    different += sum(histogram[16:])
        totals.append(
            {
                "camera_frames": samples,
                "identical_decoded": int(exact),
                "pixels_compared": total_pixels,
                "pixels_differing_by_16_or_more": different,
                "both_huds_readable": both_readable,
                "matching_huds": same_hud,
            }
        )
    return totals
