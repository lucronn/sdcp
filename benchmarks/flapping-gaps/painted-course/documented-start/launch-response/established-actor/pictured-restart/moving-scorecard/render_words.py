"""Render the two printed words from a reference DejaVu Sans Bold font."""
from base64 import b64encode
from pathlib import Path
import struct
import sys
import zlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def encode(word, font_file):
    font = ImageFont.truetype(str(font_file), 32)
    shapes = set()
    for text in (word,word.upper(),word.lower()):
        canvas = Image.new("L",(200,64))
        ImageDraw.Draw(canvas).text((4,2),text,fill=255,font=font)
        for radius in (0,1):
            plane = canvas.filter(ImageFilter.GaussianBlur(radius))
            for level in (80,128,170,208):
                ink = plane.point(lambda v: 255*(v>=level))
                ink = ink.crop(ink.getbbox())
                thumb = ink.resize((40,14),Image.Resampling.BOX).point(lambda v:255*(v>96)).convert("1")
                shapes.add(struct.pack(">70sf",thumb.tobytes(),ink.width/ink.height))
    return b64encode(zlib.compress(b"".join(sorted(shapes)),9)).decode()


if __name__ == "__main__":
    for word in ("Game","Over"):
        print(word,encode(word,Path(sys.argv[1])))
