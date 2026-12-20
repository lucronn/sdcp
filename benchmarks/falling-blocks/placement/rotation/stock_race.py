"""Recheck the frozen rotation notebook against the stock organizer's public race."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROSTER = HERE.parents[2] / "submission-output/public-roster"
sys.path.insert(0, str(ROSTER))
from stock_check import audit_file, entry_modes, read


def check(folder=HERE / "stock-race"):
    notebook, modes, provenance = entry_modes(folder, HERE)
    assert "falling-blocks" in notebook["code_cells"]
    kit = read(folder / "kit.json")
    earlier = read(ROSTER / "linux/kit.json")
    assert {k: v for k, v in kit.items() if k != "rehearse.py"} == {
        k: v for k, v in earlier.items() if k != "rehearse.py"
    }
    assert (
        kit["rehearse.py"]
        == sha256((ROSTER / "rehearse-cave-worker.py").read_bytes()).hexdigest()
    )
    assert kit["verified_game_assets"] == 62
    assert read(folder / "gateway/result.json") == {"Succeeded": True}
    registry = read(ROSTER / "games.json")
    with TemporaryDirectory() as temp:
        requested = Path(temp) / "race.json"
        requested.write_text(
            json.dumps(
                registry | {"games": {"off_line": registry["games"]["off_line"]}}
            )
        )
        report = audit_file(
            folder / "gateway/submission.parquet",
            registry=requested,
            participant_log=folder / "participant/process.log",
        )
    assert not report["unexpected_games"]
    (game,) = report["games"]
    assert (
        game["game_id"] == "off_line"
        and game["expected_s"] == 600
        and game["scheduled"] == 2999
    )
    (actual,) = read(folder / "gateway/gga_run_details.json")["per_game_results"]
    assert actual["game_id"] == "off_line" and actual["elapsed_s"] == game["elapsed_s"]
    text = (folder / "gateway/process.log").read_text()
    assert re.findall(r"^\[GGA\] Game (\d+)/(\d+): (\w+) ", text, re.M) == [
        ("1", "1", "off_line")
    ]
    assert "[GGA Gateway] Evaluation complete" in text
    return dict(
        notebook=notebook["sha256"],
        modes=modes,
        organizer=provenance["harness_commit"],
        verified_assets=kit["verified_game_assets"],
        game=game,
        participant=report["participant"],
        complete=report["complete"],
        seed=actual.get("seed"),
        restarts=actual["cadence_stats"]["relaunches"],
        replaced=actual["cadence_stats"]["replaced"],
        raw_score=actual.get("score"),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
