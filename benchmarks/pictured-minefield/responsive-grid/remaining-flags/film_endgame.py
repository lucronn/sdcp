"""Show the original game cameras, finished safe tiles, and visible flags."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from film import Camera, render
from referee import tiles
from results import study_headings


@lru_cache(maxsize=64)
def counts(camera, jpeg):
    state = tiles(np.asarray(camera.image(jpeg), dtype=np.int16), *camera.bounds)
    return state.count("open"), state.count("flag"), state.count("unknown")


def caption(camera, tick, key):
    if camera.ending and tick > camera.cutoff:
        ending = "Game over" if camera.ending == "loss" else "Ending unclassified"
        return f"{ending} · {camera.open_before_end} safe squares opened"
    opened, flags, unknown = counts(camera,key)
    if unknown:
        return "Board changing"
    return f"{opened}/80 safe squares  ·  {flags}/20 flagged"


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for arg in ("captures","chapters","output"):
        cli.add_argument(arg,type=Path)
    args=cli.parse_args()
    chapters=json.loads(args.chapters.read_bytes())
    cams={case:[Camera(args.captures/case/role,extra_headings=study_headings()) for role in ("release","trial")] for case in {c[0] for c in chapters}}
    render(cams,chapters,args.output,caption_for=caption)
