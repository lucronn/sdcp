"""Create a sheet of the distinct center numerals for visual transcription."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw, ImageFont

from verify import COUNTER, HERE

def sheet(root, target):
    examples = {}
    for folder in sorted(root.iterdir()):
        for path in sorted((folder / "pictures").glob("*.jpg")):
            with Image.open(path) as img:
                crop = img.convert("RGB").crop(COUNTER)
                key = sha256(crop.tobytes()).hexdigest()
                examples.setdefault(key, (crop, folder.name))
    out = Image.new("RGB", (400, 92 * len(examples)), "white")
    draw = ImageDraw.Draw(out)
    font = ImageFont.truetype(str(HERE.parents[1] / "site/fonts/dm-sans.ttf"), 16)
    for i, (key, (crop, case)) in enumerate(sorted(examples.items())):
        y = 92 * i
        out.paste(crop.resize((84, 82), Image.Resampling.NEAREST), (4,y+4))
        draw.text((96,y+5),case,font=font,fill="black")
        for j, line in enumerate(textwrap.wrap(key,32)):
            draw.text((96,y+32+j*21),line,font=font,fill="black")
        print(key,case)
    out.save(target)

if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args=parser.parse_args()
    sheet(args.root, args.output)
