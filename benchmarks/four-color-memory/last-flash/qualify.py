"""Reconcile the original one-minute cameras, four stock games and both Ubuntu saves."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl

from measure import HERE, compare, measure, read

BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
from roster import compare_circuits, read_circuit


def circuit(folder, previous, candidate):
    pins = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")
    games = []
    for role, release in (("previous", previous), ("candidate", candidate)):
        stage = read(folder / role / "stage.json")
        assert stage["sdk_commit"] == pins["commit"] and stage["verified_files"] == len(
            pins["files"]
        )
        assert all(stage[key] == release[key] for key in ("source", "notebook"))
        games.append(read_circuit(folder / role, release["notebook"]))
    results = compare_circuits(*games)
    assert results == read(folder / "comparison.json")
    return results


def saves(folder, candidate, notebook):
    assert sha256(notebook.read_bytes()).hexdigest() == candidate["notebook"]
    count = len(read(notebook)["cells"])
    helpers = read(HERE / "package.json")["native_helpers"]
    runs = read(folder / "saves.json")
    assert set(runs) == {"flat", "nested"}
    for layout, record in runs.items():
        log = read(folder / layout / "entry.json")
        assert record["notebook"] == log["notebook_sha256"] == candidate["notebook"]
        assert record["cells"] == log["cells"] == count
        assert sorted(log["compiled_helpers"]) == helpers
        sdk = Path("/kaggle/input") / ("competitions" if layout == "nested" else "")
        sdk = (
            sdk
            / "generalist-gaming-agent/kaggle_evaluation/gga/gga_inference_server.py"
        )
        assert log["sdk_path"] == record["sdk"] == str(sdk)
        rows = pl.read_parquet(folder / layout / "submission.parquet").to_dicts()
        assert rows == record["rows"] == [{"game_id": "placeholder", "score": 0.0}]
    return sorted(runs)


def qualify(root, notebook):
    previous = read(
        BENCH
        / "worded-game-starts/block-court/shift-descent/pending-shifts/selection/release.json"
    )
    candidate = read(HERE / "release.json")
    builds, cases, labels = (
        read(HERE / n) for n in ("builds.json", "cases.json", "linux-digits.json")
    )
    mac = measure(root / "mac-games")
    assert mac == read(HERE / "results.json")
    linux = {
        c: compare(root / "linux-games", c, labels, builds, cases) for c in ("e", "f")
    }
    for case, game in linux.items():
        assert game["seed"] == mac["games"][case]["seed"]
    stock = {
        host: circuit(root / (host + "-stock"), previous, candidate)
        for host in ("mac", "linux")
    }
    layouts = saves(root / "linux-stock/candidate/saves", candidate, notebook)
    qualified = (
        mac["registered_game_comparison_passed"]
        and all(
            g["seconds_saved_to_seven"] is not None
            and g["seconds_saved_to_seven"] >= 1
            and g["round_gain"] >= 0
            for g in linux.values()
        )
        and any(g["round_gain"] > 0 for g in linux.values())
        and all(g["qualifies"] for games in stock.values() for g in games.values())
    )
    return dict(
        qualified=qualified, linux_games=linux, stock=stock, save_layouts=layouts
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("notebook", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = qualify(args.evidence, args.notebook)
    if args.write:
        (HERE / "qualification.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(HERE / "qualification.json")
    print("Qualified:", result["qualified"])
    if not result["qualified"]:
        raise SystemExit("The two fresh sequences or the stock games missed qualification.")
