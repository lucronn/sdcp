"""Independently match visible moves and final pushes to the organizer's receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from runpy import run_path
from statistics import median
import polars as pl
from play import CASES, CRATES, HERE


def read_json(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def known_wins():
    labels = read_json(CRATES/"covered-target/ubuntu.json")["games"]
    known = {digest for game in labels.values() for digest,text in game["finish_transcription"].items()
             if "A Winner is You!" in text.splitlines()}
    return known


def inspect(folder, case, notebook):
    audit = run_path(str(CRATES/"score.py"))["audit"]
    keys = dict(ArrowRight="ArrowLeft",ArrowLeft="ArrowRight",ArrowDown="ArrowUp",ArrowUp="ArrowDown") if case=="mirrored" else None
    result = audit(folder, seconds=30, arrow_directions=keys, include_history=True, confirm_win_text=known_wins().__contains__)
    turns = lines(folder/"turns.jsonl")
    packets = read_json(folder/"pictures.json")
    practice = read_json(folder/"practice.json")
    final, = read_json(folder/"gga_run_details.json")["per_game_results"]
    parquet, = pl.read_parquet(folder/"submission.parquet").to_dicts()
    assert parquet == practice["gateway_row"] and final["seed"] == practice["seed"]
    assert practice["practice_seed_salt"] == "footsteps-" + case and practice["practice_date"] == "2030-02-16"
    assert notebook == result["notebook"]
    assert {row["tool"] for row in turns} <= {"skip","press_key"}
    opening = packets[0]["recent"][0][1]
    assert sha256((folder/"pictures"/(opening+".jpg")).read_bytes()).hexdigest() == opening
    win = result["win"]
    moving = [r for r in turns if r["tool"]=="press_key"]
    if win:
        assert all(row["frame"]<=win["request"] for row in moving)
        assert result["controls_with_following_picture"]["visual_changes"]["final_push"] == 1
    active = [row for row in turns if win is None or row["frame"]<=win["request"]]
    latency = sorted(r["relay_ms"] for r in active)
    missed = sorted(set(range(4,600,4)) - {r["frame"] for r in turns})
    result.update(opening=opening, brief=packets[0]["info"]["controls"], presses=len(moving),
                  missing_frames=missed, active_replies=len(active),
                  active_reply_ms=dict(p50=median(latency), p95=latency[ceil(.95*len(latency))-1],max=max(latency)),
                  first_press_reply_ms=next((r["relay_ms"] for r in moving),None))
    return result


def measure(root):
    pins = {"previous":read_json(CRATES/"pictured-movement/release.json")["notebook"],
            "candidate":read_json(HERE/"builds.json")["notebook"]}
    results = {}
    for case in CASES:
        both = {role:inspect(root/f"{case}-{role}",case,pin) for role,pin in pins.items()}
        a,b = both["previous"],both["candidate"]
        assert all(a[k] == b[k] for k in ("opening","seed","viewport","brief"))
        results[case] = both
    assert len({results[case]["previous"]["opening"] for case in CASES}) == len(CASES)
    pairs = [results[case] for case in CASES if case != "mirrored"]
    complete = all(v["win"] and not v["missing_frames"] and v["replies"]==149 and v["frames"]==596
                   for game in results.values() for v in game.values())
    stats = {r:dict(presses=sum(game[r]["presses"] for game in pairs),
                    win_seconds=round(sum(game[r]["win"]["seconds"] for game in pairs),2)
                    if all(game[r]["win"] for game in pairs) else None) for r in pins}
    faster = sum(int(game["candidate"]["win"]["seconds"] < game["previous"]["win"]["seconds"])
                 for game in pairs if all(v["win"] for v in game.values()))
    gain = bool(complete and faster>=2 and stats["candidate"]["win_seconds"]<stats["previous"]["win_seconds"]
                and stats["candidate"]["presses"]<stats["previous"]["presses"]
                and all(g["candidate"]["presses"]<=g["previous"]["presses"] for g in pairs))
    return dict(cases=results, ordinary=stats, complete=complete, faster_boards=faster, registered_gain=gain)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    a = p.parse_args()
    report = measure(a.root)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    for case,both in report["cases"].items():
        print(case,[(g["presses"], g["win"] and g["win"]["seconds"],g["missing_frames"]) for g in both.values()])
    print(report["ordinary"], report["registered_gain"])
