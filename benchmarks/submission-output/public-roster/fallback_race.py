"""Check the original 30-second stock rehearsal with the one-error test notebook."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from submission_output import audit_file, participant_health, roster_coverage


def read(path):
    return json.loads(path.read_bytes())


def check():
    base = HERE / "linux-callback"
    assert read(base / "kit.json") == read(HERE / "linux/kit.json")
    assert read(base / "provenance.json") == read(HERE / "linux/provenance.json")
    identity = read(HERE / "callback/verified.json")["one-error"]["notebook"]
    book = read(base / "notebook.json")
    assert book["sha256"] == identity and book["code_cells"][-2:] == [
        "test-first-error",
        "server",
    ]
    for mode in ("save-competition", "save-dataset", "participant"):
        entry = read(base / mode / "entry.json")
        assert entry["notebook_sha256"] == identity and entry["cells"] == len(
            book["code_cells"]
        )
        if mode.startswith("save-"):
            assert (
                audit_file(base / mode / "submission.parquet")["kind"]
                == "save_placeholder"
            )
    assert read(base / "gateway/result.json") == {"Succeeded": True}
    details = read(base / "gateway/gga_run_details.json")
    registry = {"default_minutes": 0.5, "games": {"off_line": {}}}
    coverage = roster_coverage(
        audit_file(base / "gateway/submission.parquet"), details, registry
    )
    assert coverage["complete"]
    (game,) = coverage["games"]
    log = base / "participant/process.log"
    health = participant_health(log)
    assert health == {"loaded_agents": 1, "callback_errors": 1, "clean": False}
    assert "ValueError: test player missed its first decision" in log.read_text()
    assert (
        game["reading"] == "unavailable"
        and game["action_errors"] == game["refused"] == game["dropped"] == 0
    )
    return dict(
        notebook=identity,
        cells=len(book["code_cells"]),
        game_id=game["game_id"],
        game_s=game["elapsed_s"],
        scheduled=game["scheduled"],
        replies=game["replies"],
        unanswered=game["unanswered"],
        gateway_action_errors=game["action_errors"],
        refused=game["refused"],
        dropped=game["dropped"],
        player=health,
        raw_reading=game["reading"],
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
