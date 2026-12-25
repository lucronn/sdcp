"""Recheck previously unreadable terminal pictures with the warehouse referee's OCR."""
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import os
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image
from tesserocr import PSM, PyTessBaseAPI

from play import BENCH, CASES, NUMBER_CASES, put, read

MODEL_SHA = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


def review(source, output, model):
    assert sha256((model / "eng.traineddata").read_bytes()).hexdigest() == MODEL_SHA
    picture = run_path(str(BENCH / "crate-pushing/score.py"))["photograph"]
    output.mkdir(exist_ok=True, parents=True)
    reports = {}
    for case in CASES:
        for role in ("previous", "trial"):
            name = case + "-" + role
            folder, dst = source / name, output / name
            dst.mkdir(exist_ok=True)
            for filename in ("first.jpg", "last.jpg", "game.tar.gz"):
                if not (dst / filename).exists():
                    os.link(folder / filename, dst / filename)
            timeline = read(folder / "timeline.json")
            result = read(folder / "result.json")
            if case not in NUMBER_CASES:
                missing = {r["picture"] for r in timeline if r["board"] is None}
                transcripts = {}
                confirmed = set()
                with TemporaryDirectory() as scratch, tarfile.open(folder / "game.tar.gz") as bundle:
                    for key in sorted(missing):
                        raw = bundle.extractfile("pictures/" + key + ".jpg").read()
                        assert sha256(raw).hexdigest() == key
                        path = Path(scratch) / (key + ".jpg")
                        path.write_bytes(raw)

                        def read_text(digest):
                            assert digest == key
                            with Image.open(path) as image, PyTessBaseAPI(path=str(model), lang="eng", psm=PSM.SPARSE_TEXT) as ocr:
                                ocr.SetImage(image)
                                transcripts[digest] = ocr.GetUTF8Text()
                            return "A Winner is You!" in transcripts[digest].splitlines()

                        try:
                            view = picture(path, key, confirm_win_text=read_text)
                        except ValueError:
                            continue
                        if view.get("won"):
                            confirmed.add(key)
                for row in timeline:
                    if row["picture"] in confirmed:
                        row["board"] = {"won": True}
                win = next((a for a, b in zip(timeline, timeline[1:]) if b["frame"] == a["frame"] + 4
                            and a["board"] == b["board"] == {"won": True}), None)
                reports[name] = {"original_win": result["win"], "text": transcripts, "reviewed": sorted(missing)}
                result["win"] = {k: win[k] for k in ("frame", "seconds", "picture")} if win else None
            put(dst / "timeline.json", timeline)
            put(dst / "result.json", result)
    return {"model_sha256": MODEL_SHA, "games": reports}


if __name__ == "__main__":
    source, output, model, receipt = map(Path, sys.argv[1:])
    put(receipt, review(source, output, model))
