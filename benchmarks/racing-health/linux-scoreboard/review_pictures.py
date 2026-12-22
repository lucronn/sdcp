"""Lay out the original score pictures with frame numbers for independent transcription."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw


def sheets(race, output):
    output.mkdir(parents=True, exist_ok=True)
    packets = json.loads((race / "pictures.json").read_bytes())
    for offset in range(0, len(packets), 100):
        page = Image.new("RGB", (1100, 530), "white")
        draw = ImageDraw.Draw(page)
        for index, packet in enumerate(packets[offset:offset + 100]):
            data = (race / "pictures" / (packet["image"] + ".jpg")).read_bytes()
            if sha256(data).hexdigest() != packet["image"]:
                raise ValueError(f"Picture mismatch at frame {packet['frame']}")
            with Image.open(BytesIO(data)) as image:
                if image.size != (640, 640):
                    raise ValueError(f"Unexpected camera geometry {image.size}")
                # The original camera places the 512 px playing surface at (64, 64).
                # Crop the printed field directly, independently of both score readers.
                score = image.crop((81, 78, 164, 113))
            x, y = (index % 10) * 110, (index // 10) * 53
            draw.text((x + 2, y), str(packet["frame"]), fill="black")
            page.paste(score, (x, y + 13))
        page.save(output / f"sheet-{1 + offset // 100}.png")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("race", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    sheets(args.race, args.output)
