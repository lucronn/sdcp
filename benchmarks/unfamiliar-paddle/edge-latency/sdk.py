"""Check both Linux notebook saves and the independent six-second stock SDK race."""
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
SDK = HERE.parents[1] / "submission-output"


def check():
    folder = HERE / "linux/sdk"
    tools = run_path(str(SDK / "current-trail/check_entry.py"))
    nb, modes, provenance = tools["entry_modes"](folder, HERE)
    assert json.loads((folder / "gateway/result.json").read_bytes()) == {"Succeeded": True}
    results = json.loads((folder / "gateway/gga_run_details.json").read_bytes())
    game, = results["per_game_results"]
    assert game["game_id"] == "off_line" and game["elapsed_s"] == 6 and game["status"] == "ok"
    assert game["steps"] == game["cadence_stats"]["replies"] == 29
    assert game["action_errors"] == game["dropped"] == game["cadence_stats"]["refused"] == 0
    assert game["render_stats"]["wall_capped_s"] is None
    file = tools["audit_file"](folder / "gateway/submission.parquet")
    row, = file["rows"]
    assert file["kind"] == "game_rows" and row["game_id"] == game["game_id"] and row["episode_status"] == "ok"
    return {"notebook": nb["sha256"], "modes": modes, "harness": provenance["harness_commit"],
            "game": game["game_id"], "seconds": game["elapsed_s"], "replies": game["steps"],
            "score_reading": row["reading"]}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
