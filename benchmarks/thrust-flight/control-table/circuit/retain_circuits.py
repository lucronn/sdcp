"""Retain each stock circuit and the original opening pictures used in the public replay."""

from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
import shutil
import sys

from run_circuits import HERE, PINS, SLOTS, digest

sys.path.insert(0, str(HERE.parents[2] / "crate-pushing/goal-check"))
from roster import GAMES, retain_circuit


def retain(root, target, slots=SLOTS):
    target.mkdir()
    for name in ("schedule.jsonl", "host.json", "packaged-tests.txt"):
        shutil.copyfile(root / name, target / name)
    for slot, role, clocks in slots:
        run = root / "runs" / slot
        dest = target / slot
        retain_circuit(run, dest, PINS[role])
        listener = json.loads((run / "notebook/listening.json").read_bytes())
        assert listener["notebook_sha256"] == PINS[role]
        listener.pop("port", None)
        (dest / "listener.json").write_text(json.dumps(listener, indent=2) + "\n")
        for game in GAMES:
            src = run / "games" / game
            if clocks:
                data = (src / "decision-timings.jsonl").read_bytes()
                (dest / game / "decision-timings.jsonl.gz").write_bytes(
                    gzip.compress(data, mtime=0)
                )
            else:
                assert not (src / "decision-timings.jsonl").exists()
            if not clocks:
                shots = {
                    row["frame"]: row["image_sha256"]
                    for row in map(
                        json.loads, (src / "turns.jsonl").read_bytes().splitlines()
                    )
                }
                folder = dest / game / "opening"
                folder.mkdir()
                for name in sorted((src / "opening").glob("*.jpg")):
                    assert digest(name) == shots[int(name.stem)]
                    shutil.copyfile(name, folder / name.name)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    retain(args.root, args.target)
