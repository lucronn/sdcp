"""Measure how long the local control remained one second behind the archived control."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from pack_pair import digest, zstd_members


def turns(archive, expected):
    if digest(archive) != expected:
        raise ValueError("January camera archive differs from its recorded digest")
    rows = None
    with zstd_members(archive) as stream:
        for item in stream:
            if item.name.removeprefix("./") == "january-released/turns.jsonl":
                if rows is not None or not item.isfile():
                    raise ValueError("Expected one original control log")
                rows = {r["frame"]: r for r in map(json.loads, stream.extractfile(item))}
    if not rows:
        raise ValueError("Missing control recording")
    return rows


def same(a, b):
    return all(a[k] == b[k] for k in ("image_sha256", "tool", "params"))


def align(previous, current):
    if list(previous) != list(range(4, 12000, 4)):
        raise ValueError("The previous control must cover all 2,999 scheduled decisions")
    missing = sorted(previous.keys() - current.keys())
    if not missing or missing != list(range(missing[0], missing[-1] + 4, 4)):
        raise ValueError("This comparison needs one contiguous gap")
    offset = len(missing) * 4
    start = missing[-1] + 4
    aligned = [f for f in current if f >= start]
    if not aligned or any(f - offset not in previous for f in aligned):
        raise ValueError("Missing comparison pictures after the gap")
    matched = [f for f in aligned if same(previous[f-offset], current[f])]
    suffix = []
    for f in reversed(aligned):
        if not same(previous[f-offset],current[f]):
            break
        suffix.append(f)
    return {
        "missing_frames": missing, "offset_frames_from_gap": offset, "offset_game_seconds": offset / 20,
        "decisions_after_gap": len(aligned), "same_clock_picture_and_move": sum(same(previous[f],current[f]) for f in aligned),
        "shifted_picture_and_move": len(matched), "consecutive_equal_at_end": len(suffix),
        "local_seconds_of_equal_suffix": [suffix[-1] / 20, suffix[0] / 20] if suffix else [],
        "historical_seconds_of_equal_suffix": [(suffix[-1] - offset) / 20, (suffix[0] - offset) / 20] if suffix else [],
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("earlier", type=Path)
    cli.add_argument("local", type=Path)
    cli.add_argument("--check", type=Path)
    a = cli.parse_args()
    previous = json.loads((HERE.parents[2] / "archives.json").read_bytes())[a.earlier.name]["sha256"]
    current = json.loads((HERE / "archive.json").read_bytes())["sha256"]
    result = align(turns(a.earlier, previous), turns(a.local, current))
    if a.check and result != json.loads(a.check.read_bytes()):
        raise ValueError("Shifted control comparison differs from the recorded result")
    print(json.dumps(result, indent=2))
