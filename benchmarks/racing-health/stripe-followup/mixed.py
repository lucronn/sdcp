"""Compare both notebooks through the end of the same eight archived episodes."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STRIPE = HERE.parent / "late-departures"
BASE = HERE.parents[1] / "odd-color-tiles/faint-colors"
sys.path.insert(0, str(BASE))
from public_replay import GAMES, compare


def fingerprint(rows):
    # The gateway can return keys in a different order in another process.
    return sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def mixed(camera, release, trial, kit, source, output, *, trial_package=STRIPE):
    games = GAMES | {"memory_hard", "memory_easy", "columns", "warehouse"}
    output.mkdir()
    packages = (BASE, trial_package)
    report = compare(camera, release, trial, kit, source, output / "mixed", packages=packages, games=games)
    starters = compare(camera, release, trial, kit, source, output / "starters", packages=packages)
    controls = [json.loads(row) for row in (output / "mixed/controls.jsonl").read_bytes().splitlines()]
    isolated = [json.loads(row) for row in (output / "starters/controls.jsonl").read_bytes().splitlines()]
    assert [row for row in controls if row["game"] in GAMES] == isolated
    report["canonical_sha256"] = fingerprint(controls)
    report["standalone_starters"] = dict(requests=len(isolated), canonical_sha256=fingerprint(isolated),
                                         matching_mixed=True, first_difference=starters["first_difference"])
    offset = 0
    for game, summary in report["games"].items():
        archive = camera / "games" / game
        rows = [json.loads(row) for row in (archive / "turns.jsonl").read_bytes().splitlines()]
        assert len(rows) == summary["verified_requests"] == 149
        original = 0
        first_difference = None
        for turn in rows:
            reply = controls[offset]
            offset += 1
            assert (game, turn["frame"]) == (reply["game"], reply["frame"])
            expected = [turn["tool"], turn["params"]]
            if expected == reply["selected"]:
                original += 1
            elif first_difference is None:
                first_difference = dict(frame=turn["frame"], request=reply["request"],
                                        original=expected, selected=reply["selected"])
        summary.update(release_matching_original=original, first_release_difference=first_difference)
    assert offset == len(controls)
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("camera", "release", "trial", "kit", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--trial-package", type=Path, default=STRIPE)
    paths = {name: path.resolve() for name, path in vars(parser.parse_args()).items()}
    print(json.dumps(mixed(**paths), indent=2))
