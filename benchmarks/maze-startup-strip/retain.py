"""Keep the raw score row and original pictured peak of an ordinary practice game."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys


def retain(raw, destination):
    receipt=json.loads((raw/"practice.json").read_bytes())
    listener=json.loads((raw/"notebook/listening.json").read_bytes())
    assert receipt["notebook_sha256"]==listener["notebook_sha256"]
    peak=receipt["displayed_peak"]
    turns=list(map(json.loads,(raw/"turns.jsonl").read_bytes().splitlines()))
    row=next(r for r in turns if r["frame"]==peak["frame"])
    jpeg=(raw/"best.jpg").read_bytes()
    digest=sha256(jpeg).hexdigest()
    assert digest==row["image_sha256"]
    pictures=destination/"pictures"
    pictures.mkdir(parents=True,exist_ok=True)
    (pictures/(digest+".jpg")).write_bytes(jpeg)
    shutil.copyfile(raw/"submission.parquet",destination/(raw.name+".parquet"))


if __name__=="__main__":
    retain(*map(Path,sys.argv[1:]))
