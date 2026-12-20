"""Compare the unchanged stock gateway on the shared desktop and the contest worker."""

from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from stock_check import stock


def compare():
    desktop_path = HERE.parent / "linux"
    worker_path = HERE / "worker-stock"
    desktop_kit = json.loads((desktop_path / "kit.json").read_bytes())
    worker_kit = json.loads((worker_path / "kit.json").read_bytes())
    assert desktop_kit == worker_kit
    primary = stock()
    separate = stock(worker_path)
    for key in ("notebook", "modes", "public_harness"):
        assert primary[key] == separate[key]
    if separate["complete"]:
        assert primary["game_order"] == separate["game_order"] == separate["started_games"]
    restarts = {}
    for host, path in (("desktop", desktop_path), ("worker", worker_path)):
        log = (path / "gateway" / "process.log").read_text()
        restarts[host] = Counter(re.findall(r"^(\w+): the browser crashed and was relaunched;", log, re.M))
    available = {g["game_id"]: g for g in separate["games"]}
    games = {}
    for before in primary["games"]:
        name = before["game_id"]
        after = available[name]
        if after.get("seed") is not None:
            assert before["seed"] == after["seed"]
        keys = ("expected_s", "elapsed_s", "episode_wall_s", "status", "scheduled", "played_grid_points", "replies", "steps",
                "steps_without_grid_receipt", "unanswered", "unplayed_grid_points",
                "game_seconds_per_wall_second", "wall_capped_s", "refused", "dropped",
                "action_errors", "relaunches", "input_timeouts", "first_attempt", "crashed_twice",
                "replay", "reading", "raw_score", "problems")
        games[name] = {
            host: {**{k: row.get(k) for k in keys}, "logged_restarts": restarts[host][name]}
            for host, row in (("desktop", before), ("worker", after))
        }
    return dict(notebook=separate["notebook"], complete=separate["complete"],
                verified_game_assets=worker_kit["verified_game_assets"], started_games=separate["started_games"],
                participant=separate["participant"], games=games)


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
