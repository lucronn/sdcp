"""Compare a game played through the normal selected link to its frozen qualification camera."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

from courts import PINS, RALLY


def camera(folder):
    packets = json.loads((folder/"pictures.json").read_bytes())
    recent = {}
    for packet in packets:
        for timestamp, digest in packet["recent"]:
            assert recent.setdefault(timestamp, digest) == digest
    turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    return recent, [(t["frame"],t["image_sha256"],t["tool"],t["params"]) for t in turns]


def check(entry, original, fresh):
    pin = PINS["trial"]["notebook"]
    assert sha256(entry.read_bytes()).hexdigest() == pin
    original_photos, original_actions = camera(original)
    fresh_photos, fresh_actions = camera(fresh)
    score = run_path(str(RALLY/"audit.py"))["score"](fresh,pin,dark_ink=True)
    assert score["complete"] and original_photos == fresh_photos and original_actions == fresh_actions
    return dict(notebook=pin, entry="runs/verified-notebooks/current.ipynb",
                matching_turns=len(fresh_actions), matching_pictures=len(fresh_photos),
                returns=score["returns"], misses=score["passes"], longest_rally=score["longest"],
                seed=score["seed"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("entry","original","fresh","output"):
        cli.add_argument(name,type=Path)
    a = cli.parse_args()
    a.output.write_text(json.dumps(check(a.entry,a.original,a.fresh),indent=2)+"\n")
