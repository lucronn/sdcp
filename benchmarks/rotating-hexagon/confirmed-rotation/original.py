"""Replay both notebooks on the old June camera up to their first different action."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "visible-landing-pair"
sys.path.insert(0, str(PREVIOUS))
from audit import lines, read, replay, save, timeline


def replay_one(folder, source, kit, role):
    pins = read(HERE / "builds.json")[role]
    return replay(
        folder,
        source,
        kit,
        role,
        pins=pins,
        recorded=read(PREVIOUS / "builds.json")["release"],
        stop_at_difference=role == "trial",
    )


def measure(folder, release, trial, kit):
    results = {}
    for role, source in (("release", release), ("trial", trial)):
        serialized = subprocess.check_output(
            [sys.executable, __file__, "replay", folder, source, kit, role], text=True
        )
        results[role] = json.loads(serialized)
    assert (
        results["release"]["replies"] == 599 and results["release"]["pictures"] == 2396
    )
    change = results["trial"]
    turns = {t["frame"]: t for t in lines(folder / "turns.jsonl")}
    _, frames = timeline(folder)
    frame = change["frame"]
    assert change["replayed"] == ["press_key", {"key": "ArrowLeft"}]
    assert change["recorded"] == ["skip", {}] and change["picture"] == frames[frame]
    later = next(
        t for t in turns.values() if t["frame"] > frame and t["tool"] != "skip"
    )
    assert [later["tool"], later["params"]] == change["replayed"]
    original = turns[frame - 8]
    assert [original["tool"], original["params"]] == change["replayed"]
    return dict(
        **results,
        original_notebook=read(folder / "practice.json")["notebook_sha256"],
        first_arrow_s=original["seconds"],
        previous_picture=frames[frame - 1],
        arrow_receipt=turns[frame - 4]["previous"],
        skip_receipt=turns[frame]["previous"],
        recorded_second_arrow_s=later["seconds"],
        seconds_gained=(later["frame"] - frame) / 20,
    )


if __name__ == "__main__":
    if sys.argv[1] == "replay":
        print(json.dumps(replay_one(*map(Path, sys.argv[2:5]), sys.argv[5])))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ("camera", "release", "trial", "kit"):
            parser.add_argument(name, type=Path)
        parser.add_argument("--check", action="store_true")
        args = parser.parse_args()
        data = measure(args.camera, args.release, args.trial, args.kit)
        if args.check:
            assert data == read(HERE / "original.json")
        else:
            save(HERE / "original.json", data)
        print(json.dumps(data))
