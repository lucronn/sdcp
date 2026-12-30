"""Measure horizontal travel after approaching a visible junction in the earlier runs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

import numpy as np


OUTCOME = "37388b9bf120ff15efe08f2adc06cc691a6292757b1a16c5bf66aae50c83d4fa"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"


def read(path, digest):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == digest
    return json.loads(data)


def camera(root, pin):
    summary = read(root / "summary.json", pin)
    arm = summary["games"]["notturn"]["live"]["candidate"]
    folder = root / "episodes/notturn"
    report = read(folder / "candidate.json", arm["report"])
    archive = folder / "candidate.tar.xz"
    assert sha256(archive.read_bytes()).hexdigest() == report["archive"]["sha256"]
    evidence = report["recorded"]["evidence"]
    images = {}
    with tarfile.open(archive, "r|xz") as tape:
        for item in tape:
            if item.name.startswith("pictures/"):
                data = tape.extractfile(item).read()
                key = Path(item.name).stem
                assert sha256(data).hexdigest() == key
                images[key] = data
            elif item.name in ("candidate/turns.jsonl", "candidate/pictures.json"):
                data = tape.extractfile(item).read()
                assert sha256(data).hexdigest() == evidence[Path(item.name).name]
                if item.name.endswith("jsonl"):
                    turns = list(map(json.loads, data.splitlines()))
                else:
                    pictures = [key for entry in json.loads(data) for _, key in entry["recent"]]
    assert len(pictures) == 1196 and len(turns) == 299
    held = set()
    for action, following in zip(turns, turns[1:]):
        receipt = following["previous"]
        assert receipt["ok"] and receipt["tool"] == action["tool"]
        if action["tool"] == "press_key":
            start = action["frame"] + 4
            assert receipt["frame"] == start
            held.update(range(start, start + action["params"]["hold_ms"] // 50))
    return {i: images[key] for i, key in enumerate(pictures, 1)}, held


def position(jpeg):
    """Measure the horizontal center separately from the branch detector."""
    from agent import game_thumbnail

    image = np.asarray(game_thumbnail(jpeg, 320))
    top = image.shape[0] // 6
    rows, cols = np.nonzero(image[top:].max(axis=2) < 132)
    if len(cols) < 30 or np.ptp(cols) > 16 or np.ptp(rows) > 16:
        return None
    return float(np.median(cols))


def measure(args):
    rounds = args.benchmarks / "round-entry"
    prior = rounds / "steering-return"
    outcome = read(prior / "outcome.json", OUTCOME)
    opening = rounds / "single-opening/opening.py"
    assert sha256(opening.read_bytes()).hexdigest() == OPENING
    run_path(str(opening))["installed"](args)
    from agent import RouteTurn

    events = []
    counts = {"held": Counter(), "released": Counter()}
    for name, pin in outcome["summaries"].items():
        if not name.startswith("fresh-"):
            continue
        frames, held = camera(prior / name, pin)
        last = 0
        for frame in range(16, 1189, 4):
            if frame - last < 12:
                continue
            current = RouteTurn.read(frames[frame])
            if not current or not .18 <= current[2] <= .36:
                continue
            previous = RouteTurn.read(frames[frame - 3])
            if not previous or current[:2] != previous[:2] or previous[2] <= current[2]:
                continue
            # Require a single state through the next four ticks, including delivery.
            states = {i in held for i in range(frame, frame + 4)}
            if len(states) != 1:
                continue
            before, after = position(frames[frame]), position(frames[frame + 8])
            if before is None or after is None:
                continue
            last = frame
            state = "held" if frame in held else "released"
            travel = (after - before) * current[1]
            counts[state]["observations"] += 1
            counts[state]["toward"] += int(travel >= 5)
            events.append(dict(board=name, frame=frame, state=state, side=current[1],
                               gap=current[2], travel_px=travel))
    return dict(player=args.pin, reference=OUTCOME, counts=counts, events=events)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(measure(cli.parse_args()), indent=2, allow_nan=False))
