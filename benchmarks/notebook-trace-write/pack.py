"""Preserve a completed maze and the raw timings around its notebook journal."""

import gzip
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "practice-cpu-share"))
from journal import restored
from pack_maze import pack as pack_maze


def pack(run, kit, output):
    trace = run.parent / (run.name + "-trace")
    config = json.loads((trace / "writer.json").read_bytes())
    raw_rows = [json.loads(line) for line in (trace / "notebook.jsonl").read_bytes().splitlines()]
    files = ["writes.bin", "collections.bin"]
    if config["writer"] == "fixed":
        binary = (trace / "notebook.bin").read_bytes()
        assert restored(binary, [r["frame"] for r in raw_rows]) == raw_rows
        files.append("notebook.bin")
    else:
        assert config["writer"] == "text" and not (trace / "notebook.bin").exists()
    pack_maze(run, kit, output)
    shutil.copyfile(trace / "writer.json", output / "writer.json")
    for name in files:
        (output / (name + ".gz")).write_bytes(gzip.compress((trace / name).read_bytes(), mtime=0))
    # The public score is read from a delivered frame in the player picture.
    receipt = json.loads((run / "practice.json").read_bytes())
    picture = run / "best.jpg"
    shutil.copyfile(picture, output / "best.jpg")
    assert receipt["displayed_peak"]["frame"] in {r["frame"] for r in raw_rows}


if __name__ == "__main__":
    pack(*(Path(s).resolve() for s in sys.argv[1:]))
