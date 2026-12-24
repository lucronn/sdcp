"""Check the single clock across a complete stock circuit against archived controls."""
from pathlib import Path
import json
import sys

from stock_compare import compare
from verify import inspect, read


def check(circuit, previous):
    receipt = read(circuit / "practice.json")
    baseline = read(previous / "practice.json")
    assert receipt["notebook_sha256"] == baseline["notebook_sha256"]
    assert receipt["game_order"] == baseline["game_order"] and len(receipt["game_order"]) == 4
    native = {r["game_id"]: r for r in read(circuit / "gga_run_details.json")["per_game_results"]}
    original = {r["game"]: r for r in baseline["episodes"]}
    result = {}
    for episode in receipt["episodes"]:
        name = episode["game"]
        folder = circuit / episode["evidence_directory"]
        current = inspect(folder, receipt=episode, native=native[name], notebook_dir=circuit / "notebook")
        assert current["seed"] == original[name]["seed"] and current["drawn"] == 600
        assert current["errors"] == current["refused"] == current["dropped"] == 0
        result[name] = {
            "measured_game": current,
            "earlier_score": original[name]["practice_score"],
            "comparison": compare(previous / name / "turns.jsonl.gz", folder / "turns.jsonl"),
        }
    slots = list(circuit.rglob("last-callback.bin"))
    assert slots == [circuit / "notebook/last-callback.bin"]
    return dict(notebook=receipt["notebook_sha256"], games=result, slot_files=len(slots),
                total_slot_bytes=slots[0].stat().st_size,
                previous_archive="https://github.com/lucronn/sdcp/releases/download/pictured-disc-samples/mac-stock-receipts.tar.zst")


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
