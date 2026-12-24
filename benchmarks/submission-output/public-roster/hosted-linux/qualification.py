"""Recheck installed notebook identities, original standard-game records and both save outputs."""

import sys
from hashlib import sha256
from pathlib import Path

import polars as pl

BENCH = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
from roster import compare_circuits, read, read_circuit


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


def verify_saves(folder, candidate, notebook, helpers):
    assert sha256(notebook.read_bytes()).hexdigest() == candidate["notebook"]
    count = len(read(notebook)["cells"])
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
