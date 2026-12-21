"""Compare the two notebooks' complete controls and pictures in the four public games."""

import argparse
import gzip
import json
import sys
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
from benchmark import RECOVERY_ID
from frozen import EARLY_ID


def load(case, identity):
    d = json.loads(gzip.decompress((HERE / (case + "-roster.json.gz")).read_bytes()))
    roster = ["off_line", "blarglike", "cavebots", "asteroid_capitalist"]
    assert d["served"] == d["receipt"]["notebook_sha256"] == identity
    assert (
        d["receipt"]["game_order"] == roster
        and d["receipt"]["practice_date"] == "2026-07-23"
    )
    index = {}
    parquet = pl.read_parquet(HERE / (case + "-roster.parquet"))
    assert parquet["game_id"].to_list() == roster
    for name, episode, official, line in zip(
        roster,
        d["receipt"]["episodes"],
        d["official"]["per_game_results"],
        parquet.to_dicts(),
        strict=True,
    ):
        assert name == episode["game"] == official["game_id"]
        assert episode["seed"] == official["seed"] and line == episode["gateway_row"]
        assert episode["raw_score"] is None and official["score"] is None
        assert (
            episode["notebook_sha256"] == identity
            and episode["source_sha256"] == d["source"]["agent.py"]
        )
        rows = d["turns"][name]
        by_frame = {r["frame"]: r for r in rows}
        assert (
            len(by_frame)
            == len(rows)
            == episode["steps"]
            == official["cadence_stats"]["replies"]
        )
        unclean = any(
            not r["previous"]["ok"]
            or r["previous"]["error"]
            or r["previous"]["dropped"]
            for r in rows[1:]
        )
        unclean = (
            unclean
            or bool(official["action_errors"] or episode["agent_errors"])
            or any(
                official["cadence_stats"].get(k, 0)
                for k in ("refused", "replaced", "dropped", "reloads", "relaunches")
            )
        )
        index[name] = (
            by_frame,
            {
                "seconds": episode["game_s"],
                "seed": episode["seed"],
                "turns": len(rows),
                "clean": not unclean,
                "missing_frames": sorted(set(range(4, 600, 4)) - by_frame.keys()),
                "pictured_value": episode["practice_score"]["value"],
                "unit": episode["practice_score"]["unit"],
                "lower_bound": episode["practice_score"]["lower_bound"],
                "wall_cap": episode["wall_capped_s"],
            },
        )
    return index


def report():
    left, right = load("recovery", RECOVERY_ID), load("early", EARLY_ID)
    games = {}
    for name, (a, control) in left.items():
        b, trial = right[name]
        assert trial["seed"] == control["seed"]
        common = sorted(a.keys() & b.keys())
        pictures = [f for f in common if a[f]["image_sha256"] == b[f]["image_sha256"]]
        actions = [
            f
            for f in common
            if (a[f]["tool"], a[f]["params"]) == (b[f]["tool"], b[f]["params"])
        ]
        games[name] = {
            "recovery": control,
            "early": trial,
            "common_frames": len(common),
            "same_pictures": len(pictures),
            "same_controls": len(actions),
            "both_picture_and_control": len(set(actions) & set(pictures)),
            "first_different_picture": next(
                (f for f in common if f not in pictures), None
            ),
            "first_different_control": next(
                (f for f in common if f not in actions), None
            ),
        }
    return games


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    result = report()
    if p.parse_args().check:
        assert result == json.loads((HERE / "public-roster.json").read_bytes())
    print(json.dumps(result, indent=2))
