"""Measure an uninterrupted forward calibration from native floor edges and control receipts."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median

import numpy as np
from PIL import Image

from survey_review import command


def measure(game, start):
    turns = [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]
    first = next(i for i,row in enumerate(turns) if row["seconds"] == start)
    observations = []
    frames = 0
    pending = False
    for row in turns[first:]:
        receipt = row["previous"]
        if pending and receipt["tool"] == "sequence":
            assert receipt["ok"] and not receipt.get("dropped") and not receipt.get("replaced")
            pending = False
        if row["tool"] == "skip":
            continue
        assert not pending
        jpeg = game / "pictures" / (row["image_sha256"] + ".jpg")
        if not jpeg.exists():
            jpeg = game / "opening" / f'{row["frame"]:05d}.jpg'
        data = jpeg.read_bytes()
        assert sha256(data).hexdigest() == row["image_sha256"]
        with Image.open(BytesIO(data)) as image:
            assert image.size == (1000,760)
            samples = np.asarray(image.crop((497,381,504,680)),dtype=np.int16)
        floor = np.median(samples[-8:],axis=(0,1))
        near = np.max(np.abs(samples-floor),axis=2) <= 17
        assert near.any(axis=0).all()
        heights = 1 + near.argmax(axis=0)
        assert np.ptp(heights) <= 1 and heights.min() >= 4
        observations.append({"seconds":row["seconds"],"frame":row["frame"],"jpeg":row["image_sha256"],
                             "native_heights":heights.tolist(),"acknowledged_frames":frames})
        action = command(row)
        if not action or action[0] != "w":
            break
        frames += action[1]
        pending = True
    assert not pending and frames > 0 and len(observations) >= 2
    before = median(observations[0]["native_heights"])
    after = median(observations[-1]["native_heights"])
    return {"recording":game.name,"observations":observations,"held_frames":frames,
            "native_speed": (300/before-300/after)/frames,
            "one_pixel_interval":[(300/(before+1)-300/(after-1))/frames,(300/(before-1)-300/(after+1))/frames]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game",type=Path)
    cli.add_argument("start",type=float)
    args = cli.parse_args()
    print(json.dumps(measure(args.game,args.start),indent=2))
