"""Compare the same four practice games across notebook versions on each host."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "flower-return"))
from mac_stock import SELECTED, circuit
from entry import compare_circuits, load_entry, read, reply_times, unpack


def ubuntu(cache, study, archive):
    package = read(study / "package.json")
    selection = read(study / "selection.json")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        unpack(cache, read(archive), root)
        games, summary = load_entry(root, package, selection)
        practice = read(root / "circuit/practice.json")
        assert practice["source_sha256"] == package["agent"]
        assert practice["practice_seed_salt"] == "selected-entry-dec23"
        details = read(root / "circuit/gga_run_details.json")["per_game_results"]
        timeouts = {row["game_id"]: row["render_stats"]["input_timeouts"] for row in details}
    return games, timeouts, summary


def mac(cache, study, archive):
    hosted = read(study / "hosted.json")
    assert hosted["release_notebook"] == read(study / "selection.json")["notebook"]
    return circuit(cache, archive, study / "package.json", hosted["returned_sha256"])


def compare(previous, current):
    old, before = previous
    new, after = current
    results = compare_circuits(old, new)
    assert before.keys() == after.keys() == results.keys()
    passed = all(game["qualifies"] for game in results.values())
    passed = passed and all(before[name] == after[name] == 0 for name in results)
    return dict(comparison=results, passed=passed,
                input_timeouts=dict(previous=before, current=after),
                reply_ms=dict(previous=reply_times(old), current=reply_times(new)))


def verify(cache):
    selection = read(HERE / "selection.json")
    assert selection["previous"] == read(SELECTED / "selection.json")["release"]
    assert selection["kaggle_version"] == read(HERE / "hosted.json")["version"]
    mac_result = compare(mac(cache, SELECTED, SELECTED / "mac-archive.json"),
                         mac(cache, HERE, HERE / "mac-entry-archive.json"))
    old = ubuntu(cache, SELECTED, SELECTED / "entry-archive.json")
    repeat = ubuntu(cache, SELECTED, HERE / "ubuntu-previous-entry.json")
    current = ubuntu(cache, HERE, HERE / "ubuntu-earlier-step.json")
    control = compare(old[:2], repeat[:2])
    linux = compare(repeat[:2], current[:2])
    linux["summary"] = current[2]
    return dict(mac=mac_result, ubuntu=linux, ubuntu_previous_repeat=control,
                passed=mac_result["passed"] and control["passed"] and linux["passed"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="Directory of downloaded archives, if available")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    print(json.dumps(verify(args.cache), indent=2, allow_nan=False))
