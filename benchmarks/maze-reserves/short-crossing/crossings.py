"""Read every pictured fourth-floor visit and its outcome from the registered game records."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import file_digest
from pathlib import Path
import gzip
import json
import tarfile

from qualify import HERE, ROLES, read


def picture(row):
    return dict(seconds=row["seconds"], frame=row["frame"], jpeg=row["image_sha256"], **row["hud"])


def visits(rows, attempts):
    result = []
    for attempt, following in zip(attempts, [*attempts[1:], None]):
        start = attempt["opening"]["frame"]
        end = following["opening"]["frame"] if following else rows[-1]["frame"] + 1
        visible = [r for r in rows if start <= r["frame"] < end and r.get("hud")]
        floor = [r for r in visible if r["hud"]["floor"] == 4]
        if not floor:
            continue
        entered = picture(floor[0])
        following_floor = next((picture(r) for r in visible if r["frame"] > entered["frame"] and r["hud"]["floor"] == 5), None)
        depletion = next((picture(r) for r in floor if r["hud"]["battery"] == 0), None)
        result.append(dict(attempt=attempt["ordinal"], entry=entered, next_floor=following_floor, depletion=depletion,
                           last_on_floor=picture(floor[-1]), peak=attempt["peak"]))
    return result


def crossing_cost(rows, outcome):
    if not outcome or not outcome["next_floor"]:
        return None
    start, end = (outcome[key]["frame"] for key in ("start", "next_floor"))
    interval = [r for r in rows if start <= r["frame"] <= end]
    if [r["frame"] for r in interval] != list(range(start, end + 1, 4)) or not all(r.get("hud") for r in interval):
        return None
    charge = [r["hud"]["battery"] for r in interval]
    changes = Counter(new - old for old, new in zip(charge, charge[1:]) if new != old)
    return dict(start_frame=start, entry_frame=end, arrows=sum(r["tool"] == "press_key" for r in interval[:-1]),
                charge_changes={str(amount): count for amount, count in sorted(changes.items())})


def inspect(label, path):
    pins = read(HERE / "archives.json")
    name = pins["pairs"][label]["practice-records.tar.gz"]
    pin = pins["files"][name]
    with path.open("rb") as source:
        if path.stat().st_size != pin["bytes"] or file_digest(source, "sha256").hexdigest() != pin["sha256"]:
            raise ValueError("Unexpected practice archive")
    with tarfile.open(path) as archive:
        result = {"visits": {}, "first_crossing_cost": {}}
        outcomes = read(HERE / (label + ".json"))["first_outcomes"]
        for role in ROLES:
            audit = json.load(archive.extractfile(role + "/audit.json"))
            with gzip.open(archive.extractfile(role + "/turns.jsonl.gz"), "rt") as stream:
                rows = list(map(json.loads, stream))
            if len(rows) != audit["matched_actions"]:
                raise ValueError("Original replay did not match every decision")
            result["visits"][role] = visits(rows, audit["attempts"])
            result["first_crossing_cost"][role] = crossing_cost(rows, outcomes.get(role))
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("label", choices=("mac-diagnostic", "ubuntu-diagnostic"))
    cli.add_argument("practice_archive", type=Path)
    args = cli.parse_args()
    print(json.dumps(inspect(args.label, args.practice_archive), indent=2))
