"""Collect ordinary games, launch clocks and the two practice runner sources."""

import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path
from runpy import run_path

from play import ORDER, SELECTED


def collect(work, packer, out):
    pack = run_path(str(packer))["pack"]
    out.mkdir()
    receipts = {}
    for tag in ("control", "trial"):
        shutil.copyfile(
            work / tag / "practice_notebook.py", out / (tag + "-runner.txt")
        )
    for i, pair in enumerate(ORDER, 1):
        for tag in pair:
            key = f"{i:02}-{tag}"
            run = work / "games" / key
            launch = json.loads(run.with_suffix(".json").read_bytes())
            receipts[key] = launch
            if launch["exit"] != 0:
                shutil.copyfile(run.with_suffix(".log"), out / (key + ".log"))
                continue
            listener = json.loads((run / "notebook/listening.json").read_bytes())
            assert listener["notebook_sha256"] == SELECTED
            launch["profile_clock"] = listener["profile_clock"]
            picture = (run / "opening/00004.jpg").read_bytes()
            digest = sha256(picture).hexdigest()
            launch["opening_image"] = digest
            (out / (digest + ".jpg")).write_bytes(picture)
            pack(run, out / (key + ".tar.xz"), timings=True)
    (out / "launches.json").write_text(json.dumps(receipts, indent=2) + "\n")
    diagnostic = work / "diagnostic-game"
    launch = json.loads((work / "diagnostic-launch.json").read_bytes())
    picture = (diagnostic / "opening/00004.jpg").read_bytes()
    launch["opening_image"] = sha256(picture).hexdigest()
    launch["profile_clock"] = json.loads(
        (diagnostic / "notebook/listening.json").read_bytes()
    )["profile_clock"]
    (out / (launch["opening_image"] + ".jpg")).write_bytes(picture)
    (out / "diagnostic-launch.json").write_text(json.dumps(launch, indent=2) + "\n")
    pack(diagnostic, out / "diagnostic.tar.xz", timings=True)


if __name__ == "__main__":
    collect(*(Path(x).resolve() for x in sys.argv[1:]))
