"""Lose only the companion English worker and check the original camera decision."""
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import agent
import menu_readback as menu

HERE = Path(__file__).resolve().parent
OPTICS = HERE.parents[2]
OPENING = HERE.parent / "ubuntu-opening.jpg"


def run(condition):
    picture=OPENING.read_bytes()
    primary, companion=menu.worker(), menu.worker(True)
    assert menu.ready(primary)
    if condition=="missing":
        with TemporaryDirectory() as empty, patch.dict(os.environ, TESSDATA_PREFIX=empty):
            assert not menu.ready(companion) and companion.unavailable
    else:
        assert menu.ready(companion)
    calls=[]
    native=primary.tsv
    def capture(image,run):
        output=native(image,run)
        calls.append((list(image.size),sha256(image.tobytes()).hexdigest(),sha256(output).hexdigest()))
        return output
    primary.tsv=capture
    if condition=="exited":
        original=companion.tsv
        attempts=[]
        def lose_first(image, run):
            if not attempts:
                attempts.append(True)
                companion.process.kill()
                companion.process.wait()
            return original(image,run)
        companion.tsv=lose_first
    point=agent.pictured_mode_start(picture,"Amber Coast Mode")
    if condition=="exited":
        assert attempts==[True]
    reference=json.loads((HERE/"mac-readings.json").read_bytes())["pairs"][0]["previous"]
    expected=[(c["size"],c["pixels"],c["tsv"]) for c in reference["calls"]]
    assert list(point)==reference["point"]
    # A healthy, restarted companion can service the second button.
    assert all(c in expected for c in calls) and len(calls)==(4 if condition=="missing" else 3)
    cases=json.loads((OPTICS/"fresh-panel.json").read_bytes())["cases"]
    negatives=[c for c in cases if c["expected"] is None]
    assert len(negatives)==12
    with ZipFile(OPTICS/"fresh-pictures.zip") as stream:
        for case in negatives:
            data=stream.read(case["camera"]+".jpg")
            assert sha256(data).hexdigest()==case["camera"]
            assert agent.pictured_mode_start(data,case["requested"]) is None
    return dict(condition=condition,point=point,primary_calls=calls,negatives_withheld=len(negatives))


if __name__=="__main__":
    import sys
    print(json.dumps(run(sys.argv[1])))
