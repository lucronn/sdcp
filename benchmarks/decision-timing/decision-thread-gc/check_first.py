"""Account for the original Linux launch that mixed two practice runner revisions."""

import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent


def verify():
    with tarfile.open(HERE / "first-linux.tar.gz") as archive:

        def raw(name):
            return archive.extractfile(name).read()

        details = json.loads(raw("gga_run_details.json"))
        callbacks = list(
            map(json.loads, raw("notebook/agent-timings.jsonl").splitlines())
        )
        collections = list(
            map(json.loads, raw("notebook/decision-gc.jsonl").splitlines())
        )
        assert len(callbacks) == len(collections)
        for timer, event in zip(callbacks, collections, strict=True):
            assert all(timer[k] == event[k] for k in ("frame", "seconds", "ok"))
            assert timer["agent_clock"] == {
                k: event[k] for k in ("start_ns", "end_ns", "session")
            }
        games = {
            g["game_id"]: {
                "status": g["status"].split(":", 1)[0],
                "turns": g.get("steps", 0),
            }
            for g in details["per_game_results"]
        }
        assert len(games) == 4
        log = raw("launcher.log").decode()
        first_errors = {
            "off_line": "cannot import name 'RaceScores' from 'race_score'",
            "blarglike": "No module named 'dungeon_attempts'",
        }
        assert all(error in log for error in first_errors.values())
        return {
            "games": games,
            "initial_import_errors": first_errors,
            "recorded_callbacks": len(callbacks),
            "complete_four_game_comparison": all(
                g["status"] == "ok" and g["turns"] == 149 for g in games.values()
            ),
        }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
