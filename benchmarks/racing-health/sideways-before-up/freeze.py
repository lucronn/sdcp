"""Replay the portable notebook on all eight selected controls and both registered winning runs."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / "visible-lookahead"))
from pair import inspect, read
from race_archives import unpack_archive


def replay(race):
    actual = list(map(json.loads, (race / "turns.jsonl").read_bytes().splitlines()))
    report = inspect(race, "trial", replay_only=True)
    assert len(actual) == len(report["choices"]) == 599
    changes = []
    for row, choice in zip(actual, report["choices"], strict=True):
        assert (
            row["frame"] == choice["frame"] and row["image_sha256"] == choice["image"]
        )
        old = [row["tool"], row["params"]]
        if old != choice["choice"]:
            changes.append(
                {
                    "frame": row["frame"],
                    "image": choice["image"],
                    "actual": old,
                    "trial": choice["choice"],
                }
            )
    return {"decisions": len(actual), "changes": changes}


def freeze(older, newer, trial, kit, scratch, *, study=HERE):
    sys.path[:0] = [str(trial), str(kit)]
    import agent

    ids = read(study / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest() == ids["trial"]["agent"]
    )
    old = HEALTH / "hold-the-racing-escape"
    recent = HEALTH / "two-fresh-road-turns"
    inputs = read(old / "fresh-archives.json")["fresh"]
    sources = read(recent / "archives.json")
    selected = read(recent / "results.json")["selected"]
    choices = read(recent / "choices.json")
    output = {}
    for road, seed in read(study / "courses.json")["primary"].items():
        case = "selected-" + road
        entry = inputs[case]
        with TemporaryDirectory(dir=scratch) as tmp:
            folder = Path(tmp) / case
            unpack_archive(entry, older / entry["asset"], folder)
            race = folder / (road + "-player")
            assert (
                read(race / "practice.json")["notebook_sha256"]
                == ids["release"]["notebook"]
            )
            row = {"seed": seed, "original": replay(race)}
        changed = "turn-" + road
        if changed in choices:
            group, name = selected[changed].split("/")
            entry = sources[group][name]
            with TemporaryDirectory(dir=scratch) as tmp:
                folder = Path(tmp) / name
                unpack_archive(entry, newer / entry["asset"], folder)
                race = folder / (road + "-player")
                assert (
                    read(race / "practice.json")["notebook_sha256"]
                    == read(recent / "builds.json")[changed]["notebook"]
                )
                row["registered"] = replay(race)
            first = next(iter(row["original"]["changes"]), None)
            choice = choices[changed]
            row["registered_first_turn"] = bool(
                first
                and (first["frame"], first["image"], first["trial"])
                == (choice["frame"], choice["image"], choice["replacement"])
            )
        output[road] = row
    return output


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("older", "newer", "trial", "kit", "scratch"):
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = freeze(
        *(
            getattr(a, n).resolve()
            for n in ("older", "newer", "trial", "kit", "scratch")
        )
    )
    dest = HERE / "frozen.json"
    if a.check:
        assert read(dest) == data
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    for road, r in data.items():
        print(
            road,
            [c["frame"] for c in r["original"]["changes"]],
            r.get("registered_first_turn"),
            len(r.get("registered", {}).get("changes", [])),
        )
