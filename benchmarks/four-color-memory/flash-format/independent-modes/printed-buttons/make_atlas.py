"""Build the two-font grayscale reference used for matching native button lettering."""
import base64
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import string
import struct
import sys
import zlib

from PIL import Image, ImageDraw, ImageFont

def build(face, output):
    aspects = bytearray()
    pixels = bytearray()
    for char in string.ascii_letters:
        for size in (15,18,20,22,25):
            for font in (ImageFont.load_default(size=size),ImageFont.truetype(face,size)):
                picture = Image.new("L",(size*2,size*2))
                ImageDraw.Draw(picture).text((2,0),char,font=font,fill=255)
                for level in (80,150):
                    box=picture.point([0 if v<=level else 255 for v in range(256)]).getbbox()
                    aspects.extend(struct.pack("<f",(box[2]-box[0])/(box[3]-box[1])))
                    pixels.extend(picture.crop(box).resize((12,16),Image.Resampling.BILINEAR).tobytes())
    raw=aspects+pixels
    encoded=base64.b85encode(zlib.compress(raw,9)).decode()
    with output.open("w") as f:
        f.write("\n# Two grayscale cuts of each character in five sizes and two typefaces.\nREFERENCE = (\n")
        for start in range(0,len(encoded),100):
            f.write('    b"'+encoded[start:start+100]+'"\n')
        f.write(")\n")
    return sha256(raw).hexdigest()

if __name__=="__main__":
    print(build(sys.argv[1],Path(sys.argv[2])))
