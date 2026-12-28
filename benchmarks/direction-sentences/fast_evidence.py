"""Recheck the frozen legend recordings with the public 20 Hz settled-slide referee."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
from runpy import run_path
import sys


SOURCES = {
    "settled-slides/judge.py": "fdebd9a6a7cdccb64c17cf61bea49ac24920469a759eb7e8e842398752e492b6",
    "merge-motion/run_board.py": "b8d0463820b173fd76a1fee1f8fa07e24ac2b4a2042458ba29ceb8618bb30109",
    "merge-timing/live.py": "1247a895b049e1c97f972b30a3f543268150370ab31d33a9c38391e205f854bf",
    "crate-pushing/score.py": "1755e15f53c6fe5396dbbf39a74a7b377aa471e358b58967c1f8b94526d5bd59",
    "crate-pushing/win-glyph.png": "d8b4458f8027a73d2528dc0f7e9ae93ba6c3a4a43f8c308fe1241da36e8f79c0",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_files(folder, original):
    if digest(folder / "inputs.json") != original["inputs_sha256"]:
        raise ValueError("The recorded game inputs changed")
    game = folder / "game"
    for name, expected in original["evidence"].items():
        if digest(game / name) != expected:
            raise ValueError("Changed recording component " + name)
    installed = {p.name: digest(p) for p in (game / "notebook").glob("*.py")}
    if sha256(json.dumps(installed, sort_keys=True).encode()).hexdigest() != original["modules_sha256"]:
        raise ValueError("Installed notebook files changed")
    return game


def pictured_changes(attempts, hashes):
    """Retain the exact two reads on each side of every credited change."""
    for item in attempts:
        if item["outcome"] != "verified":
            continue
        applied = item["applied"]
        before = [item["before_frame"], applied + 3]
        after = sorted((item["after_frame"], item["corroborated"]))
        if not item["frame"] < applied < before[0] < before[1] < after[0] < after[1]:
            raise ValueError("Unordered picture evidence")
        item["pictures"] = {str(f): hashes[f] for f in before + after}
        item["first_settled_read"] = after[0]
        item["confirmed_at"] = after[1]
    for previous, following in pairwise(attempts):
        if previous["outcome"] == following["outcome"] == "verified":
            if previous["after"] != following["before"] or previous["confirmed_at"] >= following["before_frame"]:
                raise ValueError("Discontinuous or reused slide evidence")


def measure(folder, measured, reader, board, paired, referee, live, early):
    game = check_files(folder, measured)
    rows = referee["read_pictures"](game, reader)
    if Path(sys.modules["agent"].__file__).resolve() != (reader / "agent.py").resolve():
        raise ValueError("Wrong independent number reader")
    hashes, bad = paired.camera(game, rows, referee["confirmed"])
    attempts = paired.reconcile(game, rows, hashes, bad, referee)
    counts = Counter(item["outcome"] for item in attempts)
    summary = dict(
        camera_frames=len(hashes), bad_receipt_frames=bad, missing_decisions=measured["missing_frames"],
        attempts=len(attempts), verified=counts["verified"], no_ops=counts["no_op"], unknown=counts["unknown"],
        merge_points=sum(item["gain"] for item in attempts),
        unresolved={str(item["frame"]): item["reason"] for item in attempts if item["outcome"] == "unknown"},
    )
    result = dict(original_measure=measured, summary=summary, attempts=attempts)
    board["require_coverage"](folder, result)
    live["check_inputs"](rows, measured, summary, attempts, referee["confirmed"])
    live["check_score"](attempts, summary, early, referee["slide"])
    if Counter(a["decision_only"] for a in attempts) != measured["outcome"]["move_outcomes"]:
        raise ValueError("Decision-only measurement changed")
    pictured_changes(attempts, hashes)
    return result


def compare(runs, benchmarks, parent, trial, comparison_sha256):
    path = trial / "comparison.json"
    if digest(path) != comparison_sha256:
        raise ValueError("Unexpected decision-frame comparison")
    original = json.loads(path.read_bytes())
    if not original["eligible"] or not original["walk"]["passed"]:
        raise ValueError("Original eligibility or warehouse check failed")
    if original["numbers"]["reasons"] not in ([], ["Fewer than 46 verified merge moves"]):
        raise ValueError("Numbered game has a separate live failure")
    for name, expected in SOURCES.items():
        if digest(benchmarks / name) != expected:
            raise ValueError("Changed public referee input " + name)
    reader = runs / "bar-redraw-20261227/trial/installed"
    board = run_path(str(benchmarks / "merge-motion/run_board.py"))
    paired, _ = board["load_referee"](benchmarks, reader)
    live = run_path(str(benchmarks / "merge-timing/live.py"))
    early_path = benchmarks / "merge-motion/check_early.py"
    live["verified"](early_path, live["EARLY"])
    early = run_path(str(early_path))
    referee = run_path(str(benchmarks / "animated-number-merge/check.py"))
    warehouse = run_path(str(benchmarks / "crate-pushing/score.py"))
    directions = dict(a="ArrowLeft", s="ArrowDown", w="ArrowUp", d="ArrowRight")
    report = dict(original_comparison_sha256=comparison_sha256, original_outcome=original["outcome"],
                  sources={**SOURCES, **board["PINS"], **paired.SOURCES, "merge-motion/check_early.py": live["EARLY"]},
                  walk=original["walk"], minimum_verified=46)
    for role, root in (("control", parent), ("candidate", trial)):
        walk = original["walk"][role]
        game = check_files(root / "walk", walk)
        outcome = warehouse["audit"](game, seconds=45, arrow_directions=directions, include_history=True)
        if json.loads(json.dumps(outcome)) != walk["outcome"]:
            raise ValueError("Warehouse picture evidence changed")
        report[role] = measure(root / "numbers", original["numbers"][role], reader, board, paired, referee, live, early)
    control, candidate = report["control"], report["candidate"]
    if any(control["original_measure"][k] != candidate["original_measure"][k] for k in live["MATCH"]):
        raise ValueError("Mismatched numbered boards")
    report["eligible"] = True
    report["passed"] = (not control["attempts"] and control["original_measure"]["unique_images"] == 1
                        and candidate["summary"]["verified"] >= report["minimum_verified"])
    report["outcome"] = "qualified" if report["passed"] else "measured_miss"
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("runs", "benchmarks", "parent_dir", "trial_dir", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--comparison-sha256", required=True)
    args = parser.parse_args()
    if not __debug__ or args.output.exists():
        parser.error("Enable assertions and use a fresh output path")
    report = compare(args.runs, args.benchmarks, args.parent_dir, args.trial_dir, args.comparison_sha256)
    with args.output.open("x") as stream:
        print(json.dumps(report, indent=2, allow_nan=False), file=stream)
    print(report["outcome"], report["candidate"]["summary"])
    raise SystemExit(0 if report["passed"] else 1)
