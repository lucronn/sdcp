"""Read the Q offers in labeled organizer crops and exercise mismatched prices and keys."""

import json
from hashlib import sha256
from pathlib import Path
import sys
from PIL import Image

from generator import printed_generator

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cave-practice-readback"))
from public_observer import CAVE_RECIPES, CAVE_SITE, cave_tooltip

POINT = (12, -16)


def read(image):
    site = cave_tooltip(image, POINT, (8, 34), CAVE_SITE)
    old = cave_tooltip(image, POINT, (64, 56), CAVE_RECIPES) if site else None
    fallback = printed_generator(image, POINT)
    return old, old or ("power" if site and fallback else None), fallback


def audit():
    labels = json.loads((HERE / "labels.json").read_bytes())
    images = []
    result = []
    for item in labels:
        path = HERE / "crops" / (item["source"] + ".png")
        assert sha256(path.read_bytes()).hexdigest() == item["png"]
        with Image.open(path) as src:
            image = src.convert("RGB")
        images.append(image)
        old, new, word = read(image)
        expected = {"generator": "power", "smelter": "smelter", None: None}[item["q"]]
        assert new is None or new == expected
        assert not word or expected == "power"
        assert new == old or new == expected == "power"
        result.append(
            dict(
                source=item["source"],
                use=item["use"],
                label=expected,
                short=old,
                combined=new,
                full_offer=word,
            )
        )
    original = images[33]
    assert (
        result[33]["source"].startswith("f7690c6d")
        and result[33]["short"] is None
        and result[33]["combined"] == "power"
    )
    # Paste the actual printed 2 and 5 from the Q smelter price, and the
    # W key from the next line of an independent generator/barricade offer.
    negatives = {}
    for name, donor, box, dest in (
        ("wrong key W", images[40], (45, 60, 69, 75), (45, 38)),
        ("two iron", images[43], (243, 38, 253, 53), (171, 38)),
        ("five stone", images[43], (315, 38, 325, 53), (243, 38)),
        ("missing stone unit", images[33], (301, 38, 351, 53), (258, 38)),
        ("missing Q row", images[35], (42, 38, 308, 53), (42, 38)),
    ):
        altered = original.copy()
        altered.paste(donor.crop(box), dest)
        negatives[name] = printed_generator(altered, POINT)
    negatives["clipped price"] = printed_generator(
        original.crop((0, 0, 251, 84)), POINT
    )
    negatives["wrong pointer"] = printed_generator(original, (POINT[0] + 20, POINT[1]))
    assert not any(negatives.values())
    return {"originals": result, "controls": negatives}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
