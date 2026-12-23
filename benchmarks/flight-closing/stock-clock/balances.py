"""Reconstruct stock flight earnings from the original decision pictures and organizer files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

import polars as pl


FIELDS = ("cash","ships","cash_candidates","cash_if_uncovered","cash_prefix_candidates","menu","result_cash")


def read(path):
    return json.loads(path.read_bytes())


def photo(directory, key):
    path = directory/(key+".jpg")
    data = path.read_bytes()
    if sha256(data).hexdigest() != key:
        raise ValueError(f"Changed flight picture {path.name}")
    return data


def picture_ref(row):
    return {"frame":row["frame"],"seconds":row["seconds"],"sha256":row["image_sha256"]}


def leg_evidence(earnings, rows):
    """Select the original opening, peak, and printed result photos for each reported game."""
    result = []
    for i, leg in enumerate(earnings["legs"]):
        following = earnings["legs"][i+1]["first_s"] if i+1 < len(earnings["legs"]) else float("inf")
        playing = [r for r in rows if leg["first_s"] <= r["seconds"] <= leg["last_s"]
                   and type(r.get("cash")) is int and type(r.get("ships")) is int]
        card = [r for r in rows if leg["last_s"] < r["seconds"] < following and type(r.get("result_cash")) is int]
        groups = {"opening":[picture_ref(r) for r in playing[:2]]}
        amount = leg["confirmed_peak"]
        if i == len(earnings["legs"])-1 and "closing_cash" in earnings:
            groups["peak"] = [{k:v for k,v in row.items() if k != "image"} for row in earnings["closing_cash"]["pictures"]]
        elif amount is not None:
            pair = next((p for p in zip(playing,playing[1:]) if p[0]["cash"] == p[1]["cash"] == amount
                         and 0 < p[1]["seconds"]-p[0]["seconds"] <= .8), None)
            assert pair is not None
            groups["peak"] = list(map(picture_ref,pair))
        if leg["result_cash"] is not None:
            assert card and all(r["result_cash"] == leg["result_cash"] for r in card)
            groups["result"] = list(map(picture_ref,card[:2]))
            if len(card) == 1 and leg["result_cash"] != amount:
                groups["last_live"] = [picture_ref(playing[-1])]
        value = leg["result_cash"] if leg["result_cash"] is not None else amount
        result.append({"first_s":leg["first_s"],"last_s":leg["last_s"],"reliable":leg["reliable"],
                       "started_at_zero":leg["started_at_zero"],"confirmed_peak":amount,
                       "result_cash":leg["result_cash"],"balance":value,"pictures":groups})
    return result


def verify_witnesses(legs, pictures):
    from practice_hud import pictured_panel, read_flight_menu, read_panel
    keys = set()
    for leg in legs:
        groups = {}
        for label, refs in leg["pictures"].items():
            values = []
            for ref in refs:
                data = photo(pictures,ref["sha256"])
                assert ref["seconds"] == ref["frame"]/20
                values.append(read_panel(pictured_panel(data)) or read_flight_menu(data))
                keys.add(ref["sha256"])
            groups[label] = values
        if leg["started_at_zero"]:
            assert [(v["cash"],v["ships"]) for v in groups["opening"]] == [(0,8),(0,8)]
        if leg["confirmed_peak"] is not None:
            pair = leg["pictures"]["peak"]
            assert 0 < pair[1]["seconds"]-pair[0]["seconds"] <= .8
            assert [v["cash"] for v in groups["peak"]] == [leg["confirmed_peak"]]*2
        if leg["result_cash"] is not None:
            result = groups["result"]
            assert all(v.get("menu") and v["result_cash"] == leg["result_cash"] for v in result)
            if len(result) < 2 and leg["result_cash"] != leg["confirmed_peak"]:
                assert groups["last_live"][0]["cash"] == leg["result_cash"]
                delta = leg["pictures"]["result"][0]["seconds"]-leg["pictures"]["last_live"][0]["seconds"]
                assert 0 < delta <= .8
    return keys


def evaluate(folder, witness_dir=None):
    from practice_hud import confirmed_flight_earnings, pictured_panel, read_flight_menu, read_panel
    episode = read(folder/"practice.json")
    game, = read(folder/"gga_run_details.json")["per_game_results"]
    saved, = pl.read_parquet(folder/"submission.parquet").to_dicts()
    assert episode["game"] == game["game_id"] == saved["game_id"] == "asteroid_capitalist"
    assert episode["seed"] == game["seed"] and episode["raw_score"] == game["score"]
    assert episode["gateway_row"] == saved and saved["score"] == game["normalized_score"]
    pictures = folder/"decision-pictures"
    if (folder/"last-pair.json").exists():
        final = read(folder/"last-pair.json")
    else:
        pictures = folder/"pictures"
        final = read(folder/"pictures.json")[-1]["recent"][-2:]
    rows = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    reached = []
    keys = set()
    for row in rows:
        key = row["image_sha256"]
        data = photo(pictures,key)
        assert len(data) == row["image_bytes"]
        hud = read_panel(pictured_panel(data)) or read_flight_menu(data)
        assert all(hud.get(k) == row.get(k) for k in FIELDS)
        assert row["seconds"] == row["frame"]/20 and row["grid_frames"] == 4 and row["fps"] == 20
        keys.add(key)
        reached.append(row["frame"])
    assert len(rows) == episode["steps"] and reached == sorted(set(reached))
    assert final[-1] == [rows[-1]["seconds"],rows[-1]["image_sha256"]]
    final_frames = [(s,photo(pictures,k)) for s,k in final]
    can_close = game["status"] == "ok" and episode["wall_capped_s"] is None and not any(
        episode[k] for k in ("refused","dropped","agent_errors"))
    earnings = confirmed_flight_earnings(rows,closing_frames=final_frames if can_close else ())
    assert earnings == episode["flight_earnings"]
    legs = leg_evidence(earnings, rows)
    selected = verify_witnesses(legs,pictures)
    if witness_dir is not None:
        witness_dir.mkdir(parents=True, exist_ok=True)
        for key in selected:
            shutil.copyfile(pictures/(key+".jpg"),witness_dir/(key+".jpg"))
        assert verify_witnesses(legs,witness_dir) == selected
    best = max((leg["balance"] for leg in legs if leg["reliable"]),default=None)
    total = earnings["confirmed_dollars"]
    if total is not None:
        assert all(leg["reliable"] for leg in legs) and total == sum(leg["balance"] for leg in legs)
    reference = episode["practice_reference"]
    assert reference["rule"]["reference"] == 5760 and reference["comparisons"]["highest_single_balance"]["value"] == best
    assert reference["comparisons"]["sum_across_lives"]["value"] == total
    all_keys = keys | {key for _,key in final}
    def bytes_used(group):
        return sum((pictures/(key+".jpg")).stat().st_size for key in group)
    return {"notebook":episode["notebook_sha256"],"agent":episode["source_sha256"],"seed":episode["seed"],
            "planned_minutes":episode["minutes"],"game_s":episode["game_s"],"wall_capped_s":episode["wall_capped_s"],
            "drawn":game["picture_stats"]["drawn"],"decisions":len(rows),"decision_grid":episode["decision_grid"],
            "replies":game["cadence_stats"]["replies"],"action_errors":game["action_errors"],
            "dropped":episode["dropped"],"refused":episode["refused"],"agent_errors":episode["agent_errors"],
            "reference":reference,"raw":game["score"],"submitted":saved["score"],"confirmed_restarts":earnings["confirmed_restarts"],
            "best_game":best,"sum_across_games":total,"legs":legs,"original_pictures":len(all_keys),
            "original_bytes":bytes_used(all_keys),"witness_pictures":len(selected),"witness_bytes":bytes_used(selected)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("flight",type=Path)
    cli.add_argument("--witnesses",type=Path)
    args = cli.parse_args()
    sys.path.insert(0,str(args.source.resolve()))
    print(json.dumps(evaluate(args.flight,args.witnesses),indent=2,allow_nan=False))
