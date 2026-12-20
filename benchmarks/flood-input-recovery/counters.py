"""Read the game's own move limit and completion message independently of the player."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps

from records import HERE, Records


def counters(native=None):
    with (
        tarfile.open(HERE / "observations.tar.xz") as tape,
        TemporaryDirectory() as tmp,
    ):
        rec = Records(tape)
        pictures = {}
        cases = {}
        for member in tape.getnames():
            if not member.endswith("/case.json"):
                continue
            case = member.split("/")[0]
            start = rec.json(case + "/opening.json")
            end = rec.json(case + "/end.json")
            left, top, right, bottom = start["box"]
            keys = cases[case] = dict(opening=start["image"], final=end["final"])
            for key in keys.values():
                if key in pictures:
                    continue
                image = rec.picture(key).convert("L")
                stripe = image.crop(
                    (max(0, left - 20), bottom + 17, right - 10, bottom + 34)
                )
                stripe = stripe.resize(
                    (stripe.width * 4, stripe.height * 4), Image.Resampling.LANCZOS
                )
                stripe = stripe.point(lambda n: min(255, max(0, (n - 35) * 1.65)))
                path = Path(tmp) / (key + ".png")
                ImageOps.expand(stripe, border=15, fill="white").save(path)
                pictures[key] = path
        if native:
            lines = subprocess.check_output(
                [str(native), *map(str, pictures.values())], text=True
            ).splitlines()
            words = {
                Path(path).stem: line
                for path, line in (s.split("\t", 1) for s in lines)
            }
            assert words.keys() == pictures.keys()
        else:
            words = {
                k: subprocess.check_output(
                    ["tesseract", str(path), "stdout", "-l", "eng", "--psm", "7"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                )
                for k, path in pictures.items()
            }
        values = {}
        for key, line in words.items():
            match = re.search(r"(\d+)\s*/\s*(\d+)\s*moves?", line, re.I)
            if not match:
                raise ValueError((key, line))
            values[key] = dict(
                moves=int(match[1]),
                limit=int(match[2]),
                completed="COMPLETED" in line.upper(),
                source_image=key,
            )
    return {
        case: {label: values[key] for label, key in pair.items()}
        for case, pair in cases.items()
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-reader", type=Path)
    args = parser.parse_args()
    print(json.dumps(counters(args.native_reader), indent=2, sort_keys=True))
