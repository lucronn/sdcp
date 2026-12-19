"""Read the external game's final message independently of the tile reader."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps


def read_status(path, native_reader=None):
    with Image.open(path) as image:
        line=image.convert("L").crop((0,8,image.width-11,27))
    line=ImageOps.autocontrast(ImageOps.expand(line,border=6,fill=220))
    line=line.resize((line.width*4,line.height*4),Image.Resampling.LANCZOS)
    with TemporaryDirectory() as scratch:
        photo=Path(scratch)/"message.png"
        line.save(photo)
        if native_reader:
            command=[str(native_reader),str(photo)]
        else:
            binary=shutil.which("tesseract")
            if not binary:
                raise RuntimeError("Install Tesseract with English data or supply the compiled macOS Vision reader")
            command=[binary,str(photo),"stdout","-l","eng","--psm","7"]
        text=subprocess.run(command,check=True,capture_output=True,text=True).stdout.strip()
    match=re.fullmatch(r"\s*(?:(COMPLETED)[!:.]?\s*)?Moves\s*:\s*(\d+)\s*", text, re.I)
    if match is None:
        raise ValueError(f"Unreadable final game message in {path}: {text!r}")
    return {"completed":bool(match[1]),"moves":int(match[2]),"sha256":sha256(path.read_bytes()).hexdigest()}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-reader",type=Path)
    parser.add_argument("folders",type=Path,nargs="+")
    args=parser.parse_args()
    print(json.dumps({folder.name:read_status(folder/"status-after.png",args.native_reader) for folder in args.folders},indent=2))
