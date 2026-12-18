"""Compare the Linux decision stream with the full Mac practice and verify any battery pickups."""

import gzip
import json
import sys
import polars as pl
from score import HERE, action, accepted, decisions, evidence


def check(study=HERE):
    ids = json.loads((study / "identity.json").read_bytes())
    folder = study / "linux"
    game = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    mac = json.loads(gzip.decompress((study / "april/run.json.gz").read_bytes()))
    off = game["official"]
    assert (game["requested"], game["date"], game["notebook"], game["source"]) == (
        600,
        "2026-04-17",
        ids["candidate"],
        ids["candidate_agent"],
    )
    assert (
        off["game_id"] == "blarglike"
        and off["seed"] == mac["practice"]["seed"]
        and off["status"] == "ok"
    )
    assert off["elapsed_s"] == 600 or off["elapsed_s"] == game["wall_capped"] < 600
    rows = game["rows"]
    by = {r["frame"]: r for r in rows}
    assert len(rows) == len(by) == off["steps"] and list(by) == sorted(by)
    comparison = {r["frame"]: r for r in mac["turns"]}
    common = [(r, comparison[r["frame"]]) for r in rows if r["frame"] in comparison]
    boards = [(a, b) for a, b in common if a.get("maze_tiles") and b.get("maze_tiles")]
    streak = 0
    for a, b in zip(rows, mac["turns"]):
        if (a["frame"], action(a), a.get("maze_tiles"), a.get("hud")) != (
            b["frame"],
            action(b),
            b.get("maze_tiles"),
            b.get("hud"),
        ):
            break
        streak += 1
    ev = json.loads((folder / "pairs.json").read_bytes())
    for e in ev:
        r = by[e["frame"]]
        assert r["tool"] == "press_key" and r["params"] == {
            "key": e["result"] or e["proposed"]
        }
    [parquet] = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert parquet["game_id"] == off["game_id"]
    return dict(
        requested=600,
        elapsed=off["elapsed_s"],
        wall_capped=game["wall_capped"],
        steps=len(rows),
        missing=game["grid"]["unobserved_points"],
        action_errors=off["action_errors"],
        dropped=off["dropped"],
        consecutive_matching=streak,
        compared_actions=len(common),
        matching_actions=sum(action(a) == action(b) for a, b in common),
        compared_boards=len(boards),
        matching_boards=sum(
            a["maze_tiles"] == b["maze_tiles"] and a["hud"] == b["hud"]
            for a, b in boards
        ),
        receipts=sum(accepted(b, a) for a, b in zip(rows, rows[1:])),
        redirects=[
            evidence(e, ev, by, folder, both=study.name == "both")
            for e in decisions(ev)
        ],
        raw=off["score"],
        output_score=parquet["score"],
    )


if __name__ == "__main__":
    print(json.dumps(check(HERE / "both" if "--both" in sys.argv else HERE), indent=2))
