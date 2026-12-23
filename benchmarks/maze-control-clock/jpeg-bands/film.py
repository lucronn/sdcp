"""Render the original February camera and identify the frozen decoder's copied bands."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from experiment import BYTES, HERE, Reader, SIZE, baseline, memcmp

STRIDE = 3 * SIZE[0]
BAND_ROWS = 16
FONTS = HERE.parents[2] / "site/fonts"
INK, DIM, GOLD = "#edf4f3", "#adbdc3", "#ffc875"


@lru_cache(maxsize=8)
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def copied_bands(reader, raw, expected):
    # In this diagnostic output only, mark one RGB byte per band of the previous
    # buffer. The opposite value is guaranteed to differ from the current pixel.
    old = reader.previous
    offsets = list(range(0, BYTES, BAND_ROWS * STRIDE))
    if old is not None:
        for offset in offsets:
            old[offset] = bytes([255 - expected[offset][0]])
    actual = reader.frame(raw)
    if actual is None:
        raise ValueError("The diagnostic reader rejected an eligible picture")
    copied = []
    for index, offset in enumerate(offsets):
        if old is not None and actual[offset] == old[offset]:
            copied.append(index)
            actual[offset] = expected[offset]
    # Restore and verify every byte before passing the picture to the next turn.
    if len(copied) != reader.reused.value or memcmp(expected, actual, BYTES):
        raise ValueError("Band identification differs from the frozen decoder or original camera")
    return set(copied)


def draw(raw_rgb, copied, seconds, repeated):
    image = Image.frombytes("RGB", SIZE, raw_rgb)
    thumb = image.resize((600,375), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (1280,720), "#111d25")
    dimmed = Image.blend(thumb, Image.new("RGB", thumb.size, "#14232c"), .84)
    marker = ImageDraw.Draw(dimmed)
    for band in range(63):
        if band not in copied:
            top = round(band * BAND_ROWS * thumb.height / SIZE[1])
            end = min(thumb.height, round((band+1) * BAND_ROWS * thumb.height / SIZE[1]))
            dimmed.paste(thumb.crop((0,top,thumb.width,end)), (0,top))
            marker.rectangle((0,top,5,end-1), fill=GOLD)
    canvas.paste(thumb,(28,173))
    canvas.paste(dimmed,(652,173))
    d = ImageDraw.Draw(canvas)
    d.text((28,22),"Reusing pixels between maze turns",font=font(43,True),fill=INK)
    d.text((30,82),"Same original game picture in both panels",font=font(22),fill=DIM)
    d.text((1250,83),f"{seconds:.1f} s in game   ·   Half speed",font=font(20),fill=DIM,anchor="ra")
    d.text((28,126),"Original camera",font=font(28,True),fill=INK)
    d.text((652,126),"Bright bands were decoded again",font=font(28,True),fill=INK)
    d.text((28,577),("Identical JPEG" if repeated else f"{len(copied)} of 63 bands reused"),
           font=font(40,True),fill=INK)
    d.text((30,645),("The player reused the whole preceding picture." if repeated else
                     "Dim bands came from the preceding picture. Every RGB byte matched a full decode."),
           font=font(22),fill=DIM)
    return canvas


def render(source, binary, folder, output, ledger):
    sys.path.insert(0, str(source.resolve()))
    rows = [json.loads(line) for line in (folder/"turns.jsonl").read_text().splitlines()]
    frames = [row for row in rows if 30 <= row["seconds"] <= 36]
    if len(frames) != 31:
        raise ValueError("Missing a February camera decision in the selected six seconds")
    command = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","10",
               "-i","-","-an","-c:v","libx264","-crf","17","-preset","veryfast","-pix_fmt","yuv420p",
               "-movflags","+faststart",str(output)]
    recorded = []
    previous = None
    with Reader(binary) as reader, subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for row in rows:
            seconds = row["seconds"]
            if seconds > 36:
                break
            key = row["image_sha256"]
            repeat = key == previous
            if not repeat:
                jpeg = (folder/"decision-pictures"/(key+".jpg")).read_bytes()
                if sha256(jpeg).hexdigest() != key:
                    raise ValueError("The original decision picture failed validation")
                if seconds >= 30:
                    expected = baseline(jpeg)
                    copied = copied_bands(reader,jpeg,expected)
                elif reader.frame(jpeg) is None:
                    raise ValueError("The warm-up picture failed to decode")
            if seconds >= 30:
                if repeat:
                    # The released navigator keeps a decoded picture when the JPEG is identical.
                    if reader.previous is None:
                        raise ValueError("Missing preceding RGB")
                    copied = set(range(63))
                picture = draw(reader.previous.raw,copied,seconds,repeat)
                recorded.append({"frame":row["frame"],"seconds":seconds,"image_sha256":key,
                                 "identical_jpeg":repeat,"copied_bands":sorted(copied)})
                pixels = picture.tobytes()
                for _ in range(4):
                    encoder.stdin.write(pixels)
            previous = key
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the band replay")
    ledger.write_text(json.dumps(recorded,indent=2)+"\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("source","binary","folder","output","ledger"):
        cli.add_argument(arg,type=Path)
    args = cli.parse_args()
    render(args.source,args.binary,args.folder,args.output,args.ledger)
