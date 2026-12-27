"""Check two Ubuntu downloads, their notebook saves and the four original games."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SELECTED = HERE.parents[1] / "maze-reserves/harvest-step"
sys.path.insert(0, str(SELECTED))
from check_entry import compare, load_entry, read, ubuntu, unpack


def verify_run(cache, receipt, package, pin):
    with TemporaryDirectory() as temp:
        root = Path(temp)
        unpack(cache, receipt, root)
        players, summary = load_entry(root, package, pin)
        practice = read(root / "circuit/practice.json")
        assert practice["source_sha256"] == package["agent"]
        assert practice["practice_seed_salt"] == "selected-entry-dec23"
        assert summary["participant"]["loaded_agents"] == 1
        details = read(root / "circuit/gga_run_details.json")["per_game_results"]
        timeouts = {g["game_id"]: g["render_stats"]["input_timeouts"] for g in details}
        return players, timeouts, summary


def verify(cache):
    runs = read(HERE / "ubuntu-records.json")
    selected = read(SELECTED / "selection.json")
    prior = ubuntu(cache, SELECTED, SELECTED / "ubuntu-earlier-step.json")
    repeat = verify_run(cache, runs["selected"], read(SELECTED / "package.json"), selected)
    candidate = read(HERE / "candidate.json")
    url = "https://github.com/lucronn/sdcp/releases/download/" + candidate["release"] + "/sdcp-contest.ipynb"
    trial = verify_run(cache, runs["trial"], read(HERE / "package.json"),
                       dict(candidate, url=url, size=runs["notebook_bytes"]))
    control = compare(prior[:2], repeat[:2])
    pair = compare(repeat[:2], trial[:2])
    return dict(passed=control["passed"] and pair["passed"], selected_repeat=control,
                comparison=pair, selected=repeat[2], trial=trial[2])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=HERE)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report = verify(args.cache)
    if args.check:
        assert report == read(HERE / "ubuntu.json")
        print("Ubuntu comparisons passed:", report["passed"])
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
