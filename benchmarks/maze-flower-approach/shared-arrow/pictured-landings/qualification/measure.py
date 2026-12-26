"""Score the first Ubuntu maze receipts and compare the two standard four-game rosters."""

import argparse
import gzip
from hashlib import file_digest
import json
from math import ceil
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

from native import BENCH, DAYS, HERE, PINS, read, save


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def extract(path, out):
    with tarfile.open(path) as archive:
        archive.extractall(out, filter="data")


def compare_stock(host, previous, trial, notebook, *, pins=PINS, previous_pin=None,
                  package=HERE.parent / "package.json"):
    name = host + "-stock.tar.gz"
    pin = previous_pin or read(pins["parent"].with_name("archives.json"))[name]
    assert digest(previous) == pin["sha256"] and previous.stat().st_size == pin["bytes"]
    core = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/qualification.py"))
    with TemporaryDirectory() as temp:
        inputs = []
        for role, path in (("parent", previous), ("trial", trial)):
            root = Path(temp) / role
            extract(path, root)
            inputs.append(core["read_circuit"](root / "current", read(pins[role])["notebook"]))
        games = core["compare_circuits"](*inputs)
        maze = games["blarglike"]
        a, b = maze["installed"], maze["trial"]
        maze["qualifies"] = (
            a["clean"]
            and b["clean"]
            and a["turns"] == b["turns"] == 149
            and a["seed"] == b["seed"]
            and a["unit"] == b["unit"] == "points"
            and a["value"] is not None
            and b["value"] is not None
            and b["value"] >= a["value"]
        )
        layouts = (
            core["verify_saves"](
                root / "saves",
                read(pins["trial"]),
                notebook,
                read(package)["native_helpers"],
            )
            if host == "ubuntu"
            else []
        )
    return {
        "games": games,
        "save_layouts": layouts,
        "passed": all(g["qualifies"] for g in games.values()),
    }


def compare_day(day, folder, *, days=DAYS, pins=PINS, seconds=120):
    results = {}
    rows = {}
    openings = []
    for role in days[day][1]:
        side = folder / role
        audit = read(side / "audit.json")
        assert audit["role"] == role and audit["notebook"] == read(pins[role])["notebook"]
        assert audit["pictured_date"] == days[day][0]
        openings.append(audit["opening"])
        with gzip.open(side / "turns.jsonl.gz", "rt") as ledger:
            rows[role] = list(map(json.loads, ledger))
        assert len(rows[role]) == audit["delivered"] == audit["matched_actions"]
        (native,) = read(side / "gga_run_details.json")["per_game_results"]
        cadence = native["cadence_stats"]
        results[role] = {
            k: audit[k]
            for k in (
                "notebook",
                "seed",
                "game_s",
                "organizer_status",
                "wall_capped_s",
                "delivered",
                "matched_actions",
                "missing_frames",
                "replaced",
                "refused",
                "dropped",
                "action_errors",
                "pictured_peak",
                "verified_restarts",
            )
        }
        results[role]["attempts"] = len(audit["attempts"])
        times = sorted(r["relay_ms"] for r in rows[role])
        results[role]["relay_ms"] = {
            "median": times[ceil(len(times) / 2) - 1],
            "p95": times[ceil(len(times) * 0.95) - 1],
        }
        results[role]["complete"] = (
            audit["clock_complete"]
            and audit["clean_inputs"]
            and audit["decision_slots"] == seconds * 5 - 1
            and [r["frame"] for r in rows[role]] == list(range(4, seconds * 20, 4))
            and not any(cadence[k] for k in ("replaced", "refused", "dropped", "relaunches", "reloads"))
        )
    same = openings[0] == openings[1]
    a, b = results["parent"], results["trial"]
    lower = min(a["pictured_peak"]["score"], b["pictured_peak"]["score"])
    for role, side in results.items():
        side["first_reached_lower_peak_s"] = next(
            r["seconds"] for r in rows[role] if r.get("hud") and r["hud"]["score"] >= lower
        )
    selected = {r["frame"]: r for r in rows["parent"]}
    first_difference = None
    for current in rows["trial"]:
        previous = selected.get(current["frame"])
        if previous and (previous["tool"], previous["params"]) != (current["tool"], current["params"]):
            first_difference = {
                "seconds": current["seconds"],
                "frame": current["frame"],
                "same_picture": previous["image_sha256"] == current["image_sha256"],
                "selected": [previous["tool"], previous["params"]],
                "trial": [current["tool"], current["params"]],
            }
            break
    return {
        "date": days[day][0],
        "order": list(days[day][1]),
        "same_opening": same,
        "opening_images": [r["images"] for r in openings],
        "eligible": same and a["seed"] == b["seed"] and all(r["complete"] for r in results.values()),
        "trial_minus_selected": b["pictured_peak"]["score"] - a["pictured_peak"]["score"],
        "lower_peak": lower,
        "first_different_action": first_difference,
        "players": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="operation", required=True)
    stock = modes.add_parser("stock")
    stock.add_argument("host", choices=("mac", "ubuntu"))
    for key in ("previous", "trial", "notebook"):
        stock.add_argument(key, type=Path)
    pair = modes.add_parser("pair")
    pair.add_argument("day", choices=DAYS)
    pair.add_argument("folder", type=Path, help="Extracted practice-records.tar.gz")
    for part in (stock, pair):
        part.add_argument("output", type=Path)
    args = parser.parse_args()
    outcome = (
        compare_day(args.day, args.folder)
        if args.operation == "pair"
        else compare_stock(args.host, args.previous, args.trial, args.notebook)
    )
    save(args.output, outcome)
