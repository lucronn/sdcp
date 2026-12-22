"""Select compact racing HUD references from the transcribed July camera pictures."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import ImageChops

HERE = Path(__file__).resolve().parent
PARENT_DIGITS = "5c271e2ad1209e597f583f4a5f25d0ae6eaf20fccfedb72c359c9a14baaaeb37"


def samples(july):
    from agent import track_image
    from race_score import _shape

    labels = json.loads((HERE / "july.json").read_bytes())
    assert json.loads((july / "practice.json").read_bytes())["seed"] == labels["seed"]
    groups = [set() for _ in range(10)]
    packets = json.loads((july / "pictures.json").read_bytes())
    for packet, number in zip(packets, labels["scores"], strict=True):
        if number is None:
            continue
        data = (july / "pictures" / (packet["image"] + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == packet["image"]
        red, _, blue = track_image(data).split()
        strip = ImageChops.subtract(blue, red).crop((10, 8, 64, 24))
        for index, digit in enumerate(str(number)):
            glyph = _shape(strip.crop((9 * index, 0, 9 * index + 9, strip.height)))
            assert glyph is not None
            groups[int(digit)].add(glyph)
    return groups


def derive(july, source, output):
    from race_digits import HUD_DIGITS

    parent = source / "race_digits.py"
    assert sha256(parent.read_bytes()).hexdigest() == PARENT_DIGITS
    header, hud = parent.read_text().split("HUD_DIGITS = (\n")
    added = []
    for digit, shapes in enumerate(samples(july)):
        references = list(HUD_DIGITS[digit])
        extra = []
        while shapes:
            # Add the least represented example until all observed glyphs have a near match.
            distance, shape = max((min((s ^ ref).bit_count() for ref in references), s) for s in shapes)
            if distance <= 24:
                break
            references.append(shape)
            extra.append(shape)
            shapes.remove(shape)
        marker = f"    (  # {digit}\n"
        assert hud.count(marker) == 1
        hud = hud.replace(marker, marker + "".join(f"        0x{x:072x},\n" for x in sorted(extra)))
        added.append(len(extra))
    output.write_text(header + "HUD_DIGITS = (\n" + hud)
    return added


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("july", type=Path)
    cli.add_argument("released_source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    sys.path.insert(0, str(args.released_source.resolve()))
    print("Added digit samples for 0 through 9:", derive(args.july, args.released_source, args.output))
