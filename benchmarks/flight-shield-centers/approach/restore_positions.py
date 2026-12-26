"""Reproduce the motion calibration and held-out errors from the published flight cameras."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys
import subprocess
from tempfile import TemporaryDirectory
from flight_pair import BENCH, HERE, read


def restore(cache,kit,source):
    cache.mkdir(exist_ok=True,parents=True)
    fetch=run_path(str(BENCH/"maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    history=BENCH/"flight-closing/stock-clock/steering"
    with TemporaryDirectory(dir=cache) as tmp:
        restored=Path(tmp)
        for child in ("clearance","held-clearance"):
            manifest=read(history/child/"downloads.json")
            name,=manifest
            packed=fetch(cache,"flight-visible-position-trials",name,manifest)
            subprocess.run(["tar","-xf",packed,"-C",restored],check=True)
        out=restored/"positions.json"
        games=[restored/("fresh-"+c+"-released") for c in ("d","c","e","f")]
        subprocess.run([sys.executable,HERE/"position.py",source,kit,*games,"--output",out],check=True)
        if read(out)!=read(HERE/"positions.json"):
            raise ValueError("The source cameras gave different errors")
        shape=read(HERE/"shield-shape.json")
        game=games[-1]
        row=next(r for r in map(json.loads,(game/"turns.jsonl").read_text().splitlines()) if r["frame"]==shape["frame"])
        if row["image_sha256"]!=shape["jpeg"]:
            raise ValueError("Wrong white-shield reference photograph")
        from PIL import Image
        import numpy as np
        with Image.open(game/"decision-pictures"/(shape["jpeg"]+".jpg")) as im:
            pixels=np.asarray(im.crop(shape["box"]),dtype=np.int16)
        low=pixels.min(axis=2)
        mask=(low>=184)&(pixels.max(axis=2)-low<=40)
        if ["".join("1" if v else "0" for v in line) for line in mask]!=shape["mask"]:
            raise ValueError("The original shield silhouette differs")
    print("Reproduced all four position measurements and the original shield shape.")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("cache","kit","selected_source"):
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    a=cli.parse_args()
    restore(a.cache,a.kit,a.selected_source)
