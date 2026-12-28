"""Compare a challenger to the returned scored notebook on the same four starters."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build import RELEASE


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def compare(benchmarks, control, trial, build):
    sys.path.insert(0, str(benchmarks / "ring-stacking/brief"))
    from entry import compare_circuits, read_circuit, reply_times

    earlier = benchmarks / "falling-blocks/bar-redraw"
    hosted = read(earlier / "hosted.json")
    receipt = read(build / "build.json")
    assert hosted["release_notebook"] == receipt["release"] == RELEASE
    assert receipt["notebook"] == digest(build / "sdcp-contest.ipynb")
    assert receipt["mode"] == "combined"
    for name, expected in receipt["files"].items():
        assert digest(trial / "notebook" / name) == expected, name

    reports = {}
    circuits = []
    for label, folder, identity in (
        ("scored_copy", control, hosted["returned_sha256"]),
        ("challenger", trial, receipt["notebook"]),
    ):
        practice = read(folder / "practice.json")
        assert practice["practice_seed_salt"] == "selected-entry-dec23"
        live = label == "challenger"
        expected = receipt["files"]["agent.py"] if live else read(earlier / "package.json")["agent"]
        assert practice["source_sha256"] == expected
        games = read_circuit(folder, identity, raw=live, practice_date="2026-12-23")
        detail = read(folder / "gga_run_details.json")["per_game_results"]
        timings = reply_times(games)
        for name, (turns, _) in games.items():
            timings[name]["receipts"] = sum(bool(r["previous"]) for r in turns.values())
            trace = Path("games") / name / "turns.jsonl" if live else Path(name) / "turns.jsonl.gz"
            timings[name]["trace_sha256"] = digest(folder / trace)
        reports[label] = dict(
            notebook=identity, practice_sha256=digest(folder / "practice.json"),
            input_timeouts=sum(item["render_stats"]["input_timeouts"] for item in detail),
            relay_ms=timings,
        )
        circuits.append(games)
    paired = compare_circuits(*circuits)
    passed = (all(r["qualifies"] for r in paired.values())
              and all(report["input_timeouts"] == 0 for report in reports.values()))
    return dict(control_release=RELEASE, runs=reports, comparison=paired, passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    if not __debug__:
        cli.error("Enable assertions for the circuit reader")
    for field in ("benchmarks", "control", "trial", "build", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    archive = read(args.benchmarks / "falling-blocks/bar-redraw/mac-entry-archive.json")
    assert digest(args.control) == archive["sha256"]
    with TemporaryDirectory() as folder:
        with ZipFile(args.control) as package:
            package.extractall(folder)
        report = compare(args.benchmarks.resolve(), Path(folder), args.trial, args.build)
    report["control_archive"] = archive["sha256"]
    with args.output.open("x") as stream:
        print(json.dumps(report, indent=2), file=stream)
    for game, result in report["comparison"].items():
        print(game, result["matching_controls"], result["matching_pictures"], result["trial"]["value"])
    print("passed", report["passed"])
    raise SystemExit(0 if report["passed"] else 1)
