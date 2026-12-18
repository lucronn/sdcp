"""Independently reconstruct the two ink masks from the March JPEG and verify the archived pictures."""

import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def masks(data):
    with Image.open(BytesIO(data)) as image:
        assert (
            image.format == "JPEG"
            and image.size == (1600, 1000)
            and image.mode == "RGB"
        )
        image.draft("L", (400, 250))
        assert image.size == (400, 250)
        return tuple(
            image.crop(box)
            .point([0] * threshold + [255] * (256 - threshold), "1")
            .tobytes()
            for box, threshold in [((19, 1, 86, 7), 50), ((246, 170, 305, 174), 100)]
        )


def verify(root):
    manifest = json.loads((root / "photos.json").read_bytes())

    def source(item):
        d = item["sha256"]
        b = (root / "pictures" / (d + ".jpg")).read_bytes()
        assert sha256(b).hexdigest() == d
        return b

    selected = next(
        v for v in manifest if v["run"] == "mac-march-base" and v["label"] == "title"
    )
    ref_credit, ref_prompt = masks(source(selected))
    patch = (root / "candidate.patch").read_text().replace("'\n+    '", "")
    assert (
        ref_credit.hex() in patch and f"{int.from_bytes(ref_prompt, 'big'):x}" in patch
    )
    assert sum(v.bit_count() for v in ref_prompt) == 53
    for item in manifest:
        credit, prompt = masks(source(item))
        differing = sum((a ^ b).bit_count() for a, b in zip(prompt, ref_prompt))
        eligible = credit == ref_credit and differing <= 6
        assert eligible == (item["label"] == "title"), (item, differing)
        if item["label"] == "title":
            assert item["frame"] == 4 and item["action"] == [
                "press_key",
                {"key": "Space"},
            ]
        else:
            assert item["action"][1].get("key", "").startswith("Arrow")
    return len(manifest), len({i["sha256"] for i in manifest})


if __name__ == "__main__":
    observations, distinct = verify(HERE)
    print(
        f"Checked {observations} labeled observations from {distinct} distinct original JPEGs."
    )
