"""Reconcile the organizer's capped Linux run and the recorded controls."""

import gzip
import json
from pathlib import Path

import polars as pl
from live_exit import measure

HERE = Path(__file__).resolve().parent


def check():
    folder = HERE / "linux-partial"
    with gzip.open(folder / "run.json.gz") as stream:
        game = json.load(stream)
    receipt = game["practice"]
    (actual,) = game["official"]
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert game["served"] == receipt["notebook_sha256"] == ids["candidate"]
    assert receipt["source_sha256"] == ids["candidate_agent"]
    assert actual["seed"] == receipt["seed"]
    assert actual["game_id"] == receipt["game"] == "blarglike"
    assert receipt["practice_date"] == "2026-04-17" and actual["status"] == "ok"
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [receipt["gateway_row"]]
    elapsed = actual["elapsed_s"]
    assert receipt["game_s"] == receipt["wall_capped_s"] == actual["wall_capped_s"] == elapsed
    frames = [r["frame"] for r in game["turns"]]
    assert frames == sorted(set(frames)) and len(frames) == actual["steps"] == receipt["steps"]
    grid = set(range(4, round(elapsed * 20), 4))
    assert set(frames) <= grid and receipt["decision_grid"]["unobserved_points"] == len(grid) - len(frames)
    offers = json.loads((folder / "batteries.json").read_bytes())
    for identity in ("candidate", "selected"):
        replay = json.loads((HERE / ("linux-" + identity + ".json")).read_bytes())
        assert replay["notebook"] == ids[identity]
        assert replay["matched"] == len(frames) and replay["first_difference"] is None
        assert [(o["frame"], o["recorded"], o["replayed"]) for o in replay["offers_examined"]] == [
            (e["frame"], e["issued"], e["issued"]) for e in offers]
    return dict(requested_game_s=receipt["minutes"] * 60, played_s=elapsed,
                renderer_speed=actual["render_stats"]["speed"], wall_allowance_s=actual["render_stats"]["wall_s"],
                recorded_controls=len(frames), gateway_replies=actual["cadence_stats"]["replies"],
                missing_scheduled_frames=sorted(grid - set(frames)), action_errors=actual["action_errors"],
                pictured_crossings=measure(folder))


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
