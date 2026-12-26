"""Measure the continuous photographed Game Over heading on the two fresh courses.

This offline counter uses the hand-read last picture as its reference. It is
outside the player and never supplies a label or an input to the notebook.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
from native import STUDY
sys.path.insert(0, str(STUDY))
from audit import frames


def ink(raw):
    with Image.open(BytesIO(raw)) as image:
        w,h = image.size
        box = (w//2-int(.23*h), int(.33*h), w//2+int(.23*h), int(.43*h))
        rgb = np.asarray(image.crop(box).convert("RGB"), dtype=np.int16)
    red,green,blue = rgb.transpose(2,0,1)
    return (red > 145) & (red-green > 64) & (red-blue > 75)


def read(root):
    results = {}
    for name in ("july2","july14"):
        folder = root / (name+"-revised")
        pics = frames(folder)
        last = max(pics)
        def mask(i):
            key = pics[i]
            raw = (folder/"pictures"/(key+".jpg")).read_bytes()
            if sha256(raw).hexdigest() != key:
                raise ValueError("Camera digest differs")
            return ink(raw)
        reference = mask(last)
        if reference.sum() < 400:
            raise ValueError("Insufficient heading ink in the manually inspected final picture")
        overlap = {}
        for tick in range(1, last+1):
            m = mask(tick)
            overlap[tick] = float((reference & m).sum() / (reference | m).sum())
        onset = next(i for i in overlap if overlap[i] >= .96)
        if any(overlap[i] < .96 for i in range(onset,last+1)):
            raise ValueError("Heading was interrupted before the finish")
        receipts = [json.loads(t) for t in (folder/"turns.jsonl").read_text().splitlines()]
        holds = [t for t in receipts if t["frame"] >= onset]
        byte_changes = sum(pics[i-1] != pics[i] for i in range(onset+1, last+1))
        results[name] = dict(first_frame=onset,last_frame=last,frames=last-onset+1,
            seconds=(last-onset+1)/20,first_jpeg=pics[onset],last_jpeg=pics[last],
            minimum_heading_overlap=min(overlap[i] for i in range(onset,last+1)),
            maximum_earlier_overlap=max(overlap[i] for i in range(1,onset)),
            changed_adjacent_jpegs=byte_changes,decisions_during_heading=len(holds),
            actions_during_heading={key:sum(t["tool"]==key for t in holds) for key in sorted({t["tool"] for t in holds})})
    return results


if __name__ == "__main__":
    print(json.dumps(read(Path(sys.argv[1])),indent=2))
