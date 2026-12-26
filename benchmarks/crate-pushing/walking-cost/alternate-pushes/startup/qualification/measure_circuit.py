"""Reconcile the three control changes with the same listener, actual keys and game cameras."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import sys

import polars as pl
from circuit import CASES, CRATES, MIXED, STUDY, read

sys.path.insert(0,str(CRATES/"pictured-movement"))
inspect = run_path(str(CRATES/"pictured-movement/compare.py"))["inspect"]
sys.path.insert(0,str(MIXED))
from episode_view import view


def measure(root):
    roles = {}
    for role in ("selected","candidate"):
        base = root / role
        pin = read((CRATES/"pictured-movement" if role=="selected" else STUDY)/"release.json")["notebook"]
        sessions = read(base/"episode-camera.json")
        assert [c["game"] for c in sessions] == list(CASES)
        identity = sessions[0]["listener"]
        assert all(c["listener"] == identity for c in sessions) and identity["notebook_sha256"] == pin
        actual = read(base/"notebook/listening.json")
        assert all(actual[k] == v for k,v in identity.items())
        native = read(base/"gga_run_details.json")["per_game_results"]
        saved = {r["game_id"]:r for r in pl.read_parquet(base/"submission.parquet").to_dicts()}
        games = {}
        for session, official, (room,case) in zip(sessions,native,CASES.items(),strict=True):
            assert official["game_id"] == room and not session["published"]
            assert session["first_frame"] == 4 and not session["first_action"]
            with view(base,room,official,saved[room]) as single:
                score = inspect(single,case,role,seconds=15,expected_notebook=pin,day="2030-04-18",
                                seed_salt="same-warehouse-three-mappings")
            assert session["checked"] == score["replies"]
            score["first_visible_move"] = next((e for e in score["first_moves"] if e["movement"] != "still"),None)
            score["presses"] = sum(score["keys"].values())
            games[room] = score
        roles[role] = dict(listener=identity,rooms=games,presses=sum(g["presses"] for g in games.values()),
                           wins=sum(bool(g["win"]) for g in games.values()),
                           win_seconds=round(sum(g["win"]["seconds"] for g in games.values()),2) if all(g["win"] for g in games.values()) else None)
    selected, candidate = (roles[r] for r in ("selected","candidate"))
    assert len({(g["opening"],g["brief"],tuple(g["viewport"])) for r in roles.values() for g in r["rooms"].values()}) == 1
    assert all(selected["rooms"][room]["seed"] == candidate["rooms"][room]["seed"] for room in CASES)
    passed = (candidate["wins"] == 3 and all(g["replies"]==74 and g["frames"]==296 and not g["missing_decisions"]
              and g["first_visible_move"] and g["win"]["confirmed"] for g in candidate["rooms"].values())
              and candidate["presses"] <= selected["presses"] and selected["wins"] == 3
              and candidate["win_seconds"] <= selected["win_seconds"])
    return dict(roles=roles,passed=bool(passed))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("records",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    report=measure(a.records)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    for role,r in report["roles"].items():
        print(role,r["wins"],r["presses"],r["win_seconds"],[g["missing_decisions"] for g in r["rooms"].values()])
    print("registered criteria", report["passed"])
