"""Compare the version returned by Kaggle with the release's ordinary four-game practice run."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

BENCH = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
from roster import GAMES, compare_circuits, read, read_circuit


def acknowledgments(rows):
    # A receipt first appears in the following observation.
    return {
        frame: (ack["tool"], ack["run_frame"], ack["received_frame"])
        for frame, row in rows.items()
        if (ack := row.get("previous")) and ack.get("ok")
    }


def compare(package, hosted, baseline, returned):
    if (
        hosted["status"] != "COMPLETE"
        or hosted["release_notebook"] != package["notebook"]
    ):
        raise ValueError(
            "The hosted save belongs to a different release or was incomplete."
        )
    if sorted(package["native_helpers"]) != sorted(
        hosted["compiled_helpers_in_output"]
    ):
        raise ValueError("The hosted helper set differs from the packaged release.")
    date = read(baseline / "practice.json")["practice_date"]
    a = read_circuit(baseline, package["notebook"], practice_date=date)
    b = read_circuit(returned, hosted["returned_sha256"], practice_date=date)
    drawn = {}
    for folder in (baseline, returned):
        practice = read(folder / "practice.json")
        if practice["source_sha256"] != package["agent"]:
            raise ValueError("The organizer loaded a different agent module.")
        records = read(folder / "gga_run_details.json")["per_game_results"]
        drawn[folder] = {
            entry["game_id"]: entry["picture_stats"]["drawn"] for entry in records
        }
    comparison = compare_circuits(a, b)
    for game in GAMES:
        left, right = acknowledgments(a[game][0]), acknowledgments(b[game][0])
        matched = sum(
            left[frame] == right[frame] for frame in left.keys() & right.keys()
        )
        frames = [drawn[folder][game] for folder in (baseline, returned)]
        row = comparison[game]
        row.update(drawn=frames, matching_acknowledgments=matched)
        row["qualifies"] = (
            row["qualifies"]
            and frames == [600, 600]
            and matched == len(left) == len(right) == 148
        )
    return comparison


def verify_notebooks(release, returned, package, hosted):
    raw = release.read_bytes()
    if sha256(raw).hexdigest() != package["notebook"]:
        raise ValueError("The release notebook differs from its package receipt.")
    original = json.loads(raw)
    for cell in original["cells"]:
        cell["source"] = "".join(cell["source"])
    if returned:
        saved = returned.read_bytes()
    else:
        # Reconstruct this public release's actual Kaggle serialization. A
        # different server representation needs the versioned notebook pull.
        saved = json.dumps(original, ensure_ascii=False, separators=(",", ":")).encode()
    if (
        len(saved) != hosted["returned_bytes"]
        or sha256(saved).hexdigest() != hosted["returned_sha256"]
    ):
        raise ValueError(
            "Returned bytes differ from the hosted receipt. Supply the versioned Kaggle pull."
        )
    pulled = json.loads(saved)
    expected = [(c["id"], c["cell_type"], c["source"]) for c in original["cells"]]
    actual = [(c["id"], c["cell_type"], "".join(c["source"])) for c in pulled["cells"]]
    if len(actual) != hosted["source_cells"] or actual != expected:
        raise ValueError("The hosted notebook has different executable cells.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in (
        "package",
        "hosted",
        "release_notebook",
        "baseline",
        "returned",
        "report",
    ):
        cli.add_argument(name, type=Path)
    cli.add_argument(
        "--returned-notebook",
        type=Path,
        help="Use the exact version downloaded from Kaggle.",
    )
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    package, hosted = read(args.package), read(args.hosted)
    verify_notebooks(args.release_notebook, args.returned_notebook, package, hosted)
    result = compare(package, hosted, args.baseline, args.returned)
    if args.write:
        args.report.write_text(json.dumps(result, indent=2) + "\n")
    elif read(args.report) != result:
        raise ValueError("The measured result differs from the published result.")
    if not all(row["qualifies"] for row in result.values()):
        raise SystemExit("At least one game differed or missed an observation.")
    print("All four games matched.")
