"""Check the local results against the recorded issue 374 evidence."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path


PARENT = "76aac12877dc3e8c9271773c349aec3c96ea1f2a27ff0e8c3aea3a20c274e263"
CANDIDATE = "912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f"
CODE = "43eac308751314df3b178d6608defec645d175167c7193f0d46d06b8617a2d79"


def read(path):
    return json.loads(path.read_bytes())


def source_check(folder, label, file_count, test_count):
    cells = read(folder / f"{label}-cells.json")
    suite = read(folder / f"{label}-tests.json")
    assert suite["notebook"] == cells["candidate"] and suite["successful"]
    assert suite["discovered"] == suite["tests"] == test_count
    assert not any(suite[k] for k in ("failures", "errors", "skipped", "expected_failures", "unexpected_successes"))
    assert cells["source_file_count"] == len(cells["source_files"]) == file_count
    assert suite["verified_imported_agent"] == cells["source_files"]["agent.py"]["sha256"]
    assert cells["pairs"] == 5 and len(cells["changed_cell_ids"]) == 7
    for name in ("parent", "compact"):
        times = cells["cell_setup_ms"][name]
        assert len(times) == 5 and all(len(pair) == 2 and min(pair) > 0 for pair in times)
    return cells


def wording(result, previous):
    assert result["notebook"] == CANDIDATE and result["code"] == CODE
    assert previous["notebook"] == PARENT
    for key in ("cases", "loaded", "protocol", "inputs", "challenge", "calls", "total"):
        assert result[key] == previous[key], key
    assert len(result["helpers"]) == 8 and result["helpers"].keys() == previous["helpers"].keys()
    assert len(result["cases"]) == 8
    for case in result["cases"].values():
        assert case["reference"] == {"matched": True, "decisions": 40}
        assert len(case["trials"]) == 6
        assert case["successes"] == sum(t["matched"] for t in case["trials"])
    matches = sum(case["successes"] for case in result["cases"].values())
    assert result["total"] == matches
    return dict(original_decisions=320, rewrites=48, matched=matches, calls=result["calls"])


def compare(folder, previous):
    build = read(folder / "build.json")
    current = source_check(folder, "source", 34, 1112)
    dev = source_check(folder, "dev", 28, 1106)
    assert current["parent"] == build["parent"] == PARENT
    assert current["candidate"] == build["notebook"] == CANDIDATE
    assert dev["changed_cell_ids"] == current["changed_cell_ids"] == build["changed_cells"]
    assert build["patch"] == sha256((folder / "builder.patch").read_bytes()).hexdigest()
    assert not read(folder / "imports.json")["errors"]
    files = {name: item["sha256"] for name, item in current["source_files"].items()}
    assert files == build["files"] == read(previous / "build.json")["files"]
    size = read(folder / "measurement.json")
    assert size["parent"] == read(previous / "serialization.json")
    assert size["candidate"]["released_sha256"] == CANDIDATE
    before = size["parent"]["upload_bytes"]
    after = size["candidate"]["upload_bytes"]
    assert size["limit_bytes"] == 1048576 and size["identical_modules"] == 34
    assert before - after == size["saved_bytes"] >= 102400
    assert size["free_bytes"] == 1048576 - after > 0

    stock = read(folder / "stock-comparison.json")
    original = read(previous / "stock-comparison.json")
    assert stock["passed"] and original["passed"] and stock["control_archive"] == original["control_archive"]
    assert stock["comparison"] == original["comparison"] and len(stock["comparison"]) == 4
    run = stock["runs"]["challenger"]
    assert run["notebook"] == CANDIDATE and run["input_timeouts"] == 0
    for name, pair in stock["comparison"].items():
        assert pair["qualifies"] and pair["matching_controls"] == pair["matching_pictures"] == 149
        assert run["relay_ms"][name]["receipts"] == 148

    replay = read(folder / "local-replay.json")
    earlier = read(previous / "local-replay.json")
    assert replay["notebook"] == CANDIDATE and replay["recorded_notebook"] == PARENT
    assert replay["code"] == CODE and replay["modules"] == files
    assert len(replay["native"]) == 8 and replay["native"].keys() == earlier["native"].keys()
    for key in ("games", "loaded", "freeze_sha256", "verified_pictures", "receipts", "calls", "matching_actions"):
        assert replay[key] == earlier[key], key
    assert replay["matching_actions"] == replay["calls"] == 671
    assert replay["verified_pictures"] == 2684 and replay["receipts"] == 667
    return dict(notebook=CANDIDATE, saved_bytes=before - after, free_bytes=size["free_bytes"],
                control_wording=wording(read(folder / "controls.json"), read(previous / "revised.json")),
                goal_wording=wording(read(folder / "objectives.json"), read(previous / "objectives.json")),
                starter_actions=596, starter_pictures=596, starter_receipts=592, browser_actions=671,
                browser_pictures=2684, browser_receipts=667, local_checks_passed=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("results", type=Path)
    cli.add_argument("previous", type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    args = cli.parse_args()
    print(json.dumps(compare(args.results, args.previous), indent=2))
