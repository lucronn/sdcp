"""Verify both camera streams, accepted keys, legal pushes and the visible win."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl
from play import CASES, HERE, BENCH
sys.path.insert(0, str(HERE.parent))
from score import audit, near_point, photograph


def read(path):
    return json.loads(path.read_bytes())


def inspect(game, case, role, *, seconds=30, expected_notebook=None, day="2030-01-13", seed_salt="pictured-warehouse"):
    keys = {"Arrow"+physical:"Arrow"+direction for direction,physical in zip(CASES["ordinary"][1],CASES[case][1],strict=True)}
    transcripts = read(BENCH/"worded-game-starts/direction-bindings/sentences/banner-readings.json")["games"]
    known = {key for r in transcripts.values() for key,txt in r["text"].items() if "A Winner is You!" in txt.splitlines()}
    prior = read(HERE.parent/"covered-target/ubuntu.json")["games"]
    for record in prior.values():
        known.update(key for key, text in record["finish_transcription"].items() if "A Winner is You!" in text.splitlines())
    result = audit(game, seconds=seconds, confirm_win_text=known.__contains__, arrow_directions=keys, include_history=True)
    receipts = [json.loads(line) for line in (game/"turns.jsonl").read_bytes().splitlines()]
    result["missing_decisions"] = sorted(set(range(4,seconds*20,4)) - {r["frame"] for r in receipts})
    assert set(r["tool"] for r in receipts) <= {"press_key","skip"}
    camera = read(game/"pictures.json")
    run = read(game/"practice.json")
    details, = read(game/"gga_run_details.json")["per_game_results"]
    row, = pl.read_parquet(game/"submission.parquet").to_dicts()
    assert row == run["gateway_row"] and run["seed"] == details["seed"]
    assert run["practice_seed_salt"] == seed_salt and run["practice_date"] == day
    if expected_notebook is None:
        parent = BENCH/"worded-game-starts/direction-bindings/sentences/release.json"
        expected_notebook = read(parent if role=="selected" else HERE/"candidate.json")["notebook"]
    assert result["notebook"] == expected_notebook
    fixture = read(HERE.parent/"goal-check"/f"fixture-{CASES[case][0]}.json")
    assert camera[0]["info"]["controls"] == fixture["controls"]
    result["opening"] = camera[0]["recent"][0][1]
    result["brief"] = camera[0]["info"]["controls"]
    result["physical_to_pictured"] = keys
    if result["win"]:
        win = result["win"]
        win["physical_key"] = next(k for k,v in keys.items() if v==win["key"])
    @lru_cache(maxsize=256)
    def photo(key):
        return photograph(game/"pictures"/(key+".jpg"),key,confirm_win_text=known.__contains__)
    events = []
    for before,after in zip(receipts,receipts[1:]):
        if before["tool"] != "press_key":
            continue
        a,b = photo(before["image_sha256"]),photo(after["image_sha256"])
        if a.get("won") or b.get("won"):
            continue
        x,y = a["player"]
        nx,ny = b["player"]
        arrow = before["key"]
        if near_point((x,y),(nx,ny)):
            actual = "still"
        elif abs(nx-x)>abs(ny-y):
            actual = "Right" if nx>x else "Left"
        else:
            actual = "Down" if ny>y else "Up"
        if actual != "still":
            assert "Arrow"+actual == keys[arrow]
        events.append(dict(request=before["frame"],applied=after["previous"]["run_frame"],seen=after["frame"],
                           key=arrow, movement=actual, before=before["image_sha256"], after=after["image_sha256"]))
    result["stationary_keys"] = sum(r["movement"]=="still" for r in events)
    result["first_moves"] = events[:12]
    result["keys_with_following_receipt"] = result["controls_with_following_picture"]["inputs_with_next_receipt"]
    result["parked_at_end"] = len(photo(camera[-1]["image"]).get("green",[])) if not result["win"] else result["win"]["crates"]
    return result


def compare(root, output):
    games = {}
    for case in CASES:
        for role in ("selected","candidate"):
            name = case+"-"+role
            games[name] = inspect(root/name/"game",case,role)
        selected,candidate = (games[case+"-"+r] for r in ("selected","candidate"))
        assert all(selected[k]==candidate[k] for k in ("opening","seed","brief","viewport","frames"))
    for role in ("selected","candidate"):
        assert len({games[c+"-"+role]["opening"] for c in ("ordinary","horizontal","both")})==1
        assert games["ordinary-"+role]["opening"] != games["transfer-"+role]["opening"]
    data = dict(games=games)
    output.write_text(json.dumps(data,indent=2)+"\n")
    for name,g in games.items():
        print(name,g["win"] and g["win"]["seconds"],g["parked_at_end"],g["stationary_keys"],flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    compare(args.root,args.output)
