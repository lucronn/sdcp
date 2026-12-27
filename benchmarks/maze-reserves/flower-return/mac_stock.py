"""Compare the first four Mac practice games with the selected player's hosted copy."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SELECTED = HERE.parents[1] / "ring-stacking/brief"
sys.path.insert(0, str(SELECTED))
from entry import compare_circuits, read, read_circuit, reply_times, unpack


def circuit(root, archive, package, identity):
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        unpack(root, read(archive), folder)
        practice = read(folder / "practice.json")
        assert practice["source_sha256"] == read(package)["agent"]
        assert practice["practice_seed_salt"] == "selected-entry-dec23"
        games = read_circuit(folder, identity, practice_date="2026-12-23")
        results = read(folder / "gga_run_details.json")["per_game_results"]
        timeouts = {r["game_id"]: r["render_stats"]["input_timeouts"] for r in results}
        return games, timeouts


def compare(cache, study=HERE):
    reference = read(SELECTED / "hosted.json")["returned_sha256"]
    trial = read(study / "package.json")["notebook"]
    old, before = circuit(cache, SELECTED / "mac-archive.json", SELECTED / "package.json", reference)
    new, after = circuit(cache, study / "mac-stock-archive.json", study / "package.json", trial)
    games = compare_circuits(old, new)
    passed = all(item["qualifies"] for item in games.values()) and not any(before.values()) and not any(after.values())
    return dict(selected_copy=reference, trial=trial, comparison=games, passed=passed,
                input_timeouts=dict(selected=before, trial=after),
                reply_ms=dict(selected=reply_times(old), trial=reply_times(new)))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=HERE, help="Study folder for the trial archives")
    parser.add_argument("cache", type=Path, help="Reuse downloaded archives here when available")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    print(json.dumps(compare(args.cache, args.study), indent=2, allow_nan=False))
