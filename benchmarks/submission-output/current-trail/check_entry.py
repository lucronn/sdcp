"""Check the retained contest notebook's two saves and the unmodified public gateway rerun."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from submission_output import audit_file


def read(path):
    return json.loads(path.read_bytes())


def check():
    identity = read(HERE.parents[1] / "growing-trail/long-games/identity.json")
    notebook = read(HERE / "notebook.json")
    assert identity["candidate"] == notebook["sha256"]
    helpers = set(
        read(HERE.parent / "records/participant/entry.json")["compiled_helpers"]
    )
    modes = {}
    for name, mount in (
        ("save-competition", "competitions/generalist-gaming-agent"),
        ("save-dataset", "generalist-gaming-agent"),
        ("participant", "competitions/generalist-gaming-agent"),
    ):
        entry = read(HERE / name / "entry.json")
        assert (
            entry["sdk_path"]
            == f"/kaggle/input/{mount}/kaggle_evaluation/gga/gga_inference_server.py"
        )
        assert (
            entry["agent_sha256"] == identity["agent"]
            and entry["notebook_sha256"] == notebook["sha256"]
        )
        assert set(entry["compiled_helpers"]) == helpers and len(helpers) == 6
        assert (
            entry["cells"] == len(notebook["code_cells"])
            and notebook["code_cells"][-1] == "server"
        )
        modes[name] = {"cells": entry["cells"], "native_helpers": len(helpers)}
        if name.startswith("save-"):
            audit = audit_file(HERE / name / "submission.parquet")
            assert audit["kind"] == "save_placeholder"
            modes[name]["file"] = audit["kind"]
    provenance = read(HERE / "provenance.json")
    assert provenance == read(HERE.parent / "records/provenance.json")
    assert read(HERE / "gateway/result.json") == {"Succeeded": True}
    outcome = audit_file(HERE / "gateway/submission.parquet")
    (row,) = outcome["rows"]
    (game,) = read(HERE / "gateway/gga_run_details.json")["per_game_results"]
    assert (
        outcome["kind"] == "game_rows"
        and row["game_id"] == game["game_id"] == "off_line"
    )
    assert row["reading"] == "unavailable" and row["episode_status"] == "ok"
    assert game["score"] is None and game["render_stats"]["wall_capped_s"] is None
    assert game["render_stats"]["game_s"] == game["elapsed_s"] == 30
    assert game["steps"] == game["cadence_stats"]["replies"] > 0
    assert (
        game["action_errors"]
        == game["dropped"]
        == game["cadence_stats"]["refused"]
        == 0
    )
    return dict(
        notebook=notebook["sha256"],
        modes=modes,
        seconds=game["elapsed_s"],
        replies=game["steps"],
        refused=game["cadence_stats"]["refused"],
        errors=game["action_errors"],
        dropped=game["dropped"],
        game_reading=row["reading"],
        harness=provenance["harness_commit"],
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
