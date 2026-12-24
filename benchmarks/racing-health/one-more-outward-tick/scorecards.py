"""Collect the unique printed scores from the original paired recordings."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, ImageFont

from practice_pair import HERE, ROLES, read
from pair import save
from race_archives import unpack_archive
from score import cards


def collect(archives, study=HERE):
    images = {}
    exposures = {}
    for group, entries in read(study / "archives.json").items():
        for road, item in entries.items():
            with TemporaryDirectory() as tmp:
                folder = Path(tmp) / road
                unpack_archive(item, archives / item["asset"], folder)
                for role in ROLES:
                    for card, image in cards(folder / (road + "-" + role)):
                        key = card["score_crop"]
                        if key in images and images[key].tobytes() != image.tobytes():
                            raise ValueError("Different score crops with the same name")
                        images[key] = image.copy()
                        exposures.setdefault(key, []).append(
                            [group, road, role, card["frame"]]
                        )
    sheet = Image.new("RGB", (880, max(1, (len(images) + 1) // 2) * 66), "#faf8ef")
    draw = ImageDraw.Draw(sheet)
    boxes = {}
    for index, key in enumerate(sorted(images)):
        x = 440 * (index % 2)
        y = 66 * (index // 2)
        draw.text(
            (x + 8, y + 18),
            key[:14],
            fill="#192723",
            font=ImageFont.load_default(size=17),
        )
        sheet.paste(images[key], (x + 191, y + 9))
        boxes[key] = (x + 191, y + 9, x + 191 + images[key].width, y + 9 + images[key].height)
    return sheet, exposures, boxes


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("--study", type=Path, default=HERE)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    study = args.study.resolve()
    sheet, exposures, boxes = collect(args.archives.resolve(), study)
    if args.write:
        sheet.save(study / "scorecards.png")
        save(study / "score-crops.json", exposures)
    else:
        retained = Image.open(study / "scorecards.png").convert("RGB")
        if exposures != read(study / "score-crops.json") or any(
            sha256(retained.crop(box).tobytes()).hexdigest() != key for key, box in boxes.items()
        ):
            raise ValueError("Printed score crops differ")
    print(len(exposures), "distinct score crops")
