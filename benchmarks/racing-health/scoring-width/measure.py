"""Measure scoring-stripe time and match a pair of stock races to their original pictures."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def inspect(race):
    from agent import track_image
    from race_score import read_race_score, read_racing_line, summarize_races

    practice = read(race / "practice.json")
    official, = read(race / "gga_run_details.json")["per_game_results"]
    saved, = pl.read_parquet(race / "submission.parquet").to_dicts()
    assert saved == practice["gateway_row"] and saved["game_id"] == official["game_id"] == "off_line"
    assert official["seed"] == practice["seed"] and official["score"] == practice["raw_score"]
    turns = [json.loads(line) for line in (race / "turns.jsonl").read_bytes().splitlines()]
    packets = read(race / "pictures.json")
    assert len(packets) == len(turns) == practice["steps"] == official["steps"]
    if not turns:
        raise ValueError("No recorded decisions")
    fps, cadence = turns[0]["fps"], turns[0]["grid_frames"]

    @lru_cache(maxsize=32)
    def observe(key):
        jpeg = (race / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        board = track_image(jpeg)
        screen, points = read_race_score(board)
        stripe = read_racing_line(board) if screen == "racing" else None
        return screen, points, stripe

    counts = Counter()
    decisions = []
    original = []
    discrepancies = 0
    camera = {}
    for pkt, turn in zip(packets, turns, strict=True):
        assert (pkt["frame"], pkt["image"]) == (turn["frame"], turn["image_sha256"])
        assert pkt["recent"][-1][1] == pkt["image"]
        for second, key in pkt["recent"]:
            tick = round(second * fps)
            if tick in camera and camera[tick] != key:
                raise ValueError(f"Conflicting camera pictures at frame {tick}")
            camera[tick] = key
        screen, points, stripe = observe(pkt["image"])
        original.append((turn["frame"], turn["race_screen"], turn["race_score"]))
        discrepancies += (screen, points, stripe) != (turn["race_screen"], turn["race_score"], turn.get("race_line"))
        decisions.append((turn["frame"], screen, points))
    last_screen = None
    returns = 0
    for tick in sorted(camera):
        screen, points, stripe = observe(camera[tick])
        if screen == "menu":
            returns += last_screen == "racing"
            counts["menu"] += 1
        elif screen == "racing":
            counts[stripe or "unknown"] += 1
        else:
            counts["unknown"] += 1
        last_screen = screen
    summary = summarize_races(decisions)
    assert summarize_races(original) == practice["racing"]
    drawn = official["picture_stats"]["drawn"]
    expected_drawn = round(practice["minutes"] * 60 * fps)
    expected_frames = list(range(cadence, expected_drawn, cadence))
    complete = (official["status"] == "ok" and drawn == expected_drawn and
                official["elapsed_s"] == practice["minutes"] * 60 and
                [turn["frame"] for turn in turns] == expected_frames and
                sorted(camera) == list(range(1, expected_frames[-1] + 1)) and
                official["cadence_stats"]["replies"] == len(turns) and
                all(t["previous"].get("ok") and not t["previous"].get("dropped") for t in turns[1:]) and
                not any((official["action_errors"], official["dropped"], official["cadence_stats"]["refused"],
                         official["render_stats"]["input_timeouts"], practice["agent_errors"], practice["wall_capped_s"])))
    closing = dict(frame=turns[-1]["frame"], score=decisions[-1][2], image=turns[-1]["image_sha256"])
    if decisions[-1][1] == "menu":
        confirmed = bool(summary["completed_scores"] and closing["score"] is not None
                         and summary["completed_scores"][-1] == closing["score"])
    else:
        confirmed = (closing["score"] is not None and summary["ongoing_through_frame"] == closing["frame"]
                     and summary["ongoing_score"] == closing["score"])
    return dict(notebook=practice["notebook_sha256"], seed=practice["seed"], date=practice["practice_date"],
                salt=practice.get("practice_seed_salt"), seconds=official["elapsed_s"], drawn=drawn, turns=len(turns),
                camera_frames=len(camera), camera_counts={k: counts[k] for k in ("green", "purple", "menu", "unknown")},
                game_overs=returns, final=closing, final_confirmed=confirmed, complete=complete, raw=official["score"],
                saved=saved["score"], peak=summary["best_visible"], recorded_peak=practice["racing"]["best_visible"],
                changed_decision_readings=discrepancies), turns, packets


def paired(left, right):
    baseline, a, pa = left
    candidate, b, pb = right
    assert (baseline["date"], baseline["salt"], baseline["seed"]) == (candidate["date"], candidate["salt"], candidate["seed"])
    assert pa[0]["image"] == pb[0]["image"]
    first = None
    common = 0
    def history(turn, packet):
        prior = turn["previous"]
        receipt = tuple(prior.get(key) for key in ("tool", "ok", "error", "received_frame", "run_frame", "frame"))
        return turn["frame"], packet["recent"], packet["held"], receipt

    for x, y, px, py in zip(a, b, pa, pb):
        if history(x, px) != history(y, py):
            break
        old, trial = [x["tool"], x["params"]], [y["tool"], y["params"]]
        if old != trial:
            first = dict(frame=x["frame"], seconds=x["seconds"], image=px["image"], held=px["held"],
                         released=old, trial=trial)
            break
        common += 1
    points = [race["final"]["score"] for race in (baseline, candidate)]
    return dict(shared_controls_before_split=common, first_different_control=first,
                green_delta=candidate["camera_counts"]["green"]-baseline["camera_counts"]["green"],
                score_delta=None if None in points else points[1]-points[0],
                game_over_delta=candidate["game_overs"]-baseline["game_overs"])


def study(root, fixtures):
    from run import ROADS
    ids = read(HERE / "builds.json")
    host = read(root / "host.json")
    assert (host["system"], host["arch"], host["notebooks"]) == ("Linux", "x86_64", ids["notebook"])
    schedule = [json.loads(v) for v in (root / "schedule.jsonl").read_bytes().splitlines()]
    assert [(r["race"], r["event"]) for r in schedule] == [(n, e) for n, *_ in ROADS for e in ("start", "finish")]
    assert all(i["clock_ns"] < j["clock_ns"] for i, j in zip(schedule, schedule[1:]))
    games = {}
    for name, role, date, salt in ROADS:
        run = games[name] = inspect(root / name)
        assert run[0]["changed_decision_readings"] == 0
        assert (run[0]["notebook"], run[0]["date"], run[0]["salt"]) == (ids["notebook"][role], date, salt)
    pairs = {name: paired(games[name+"-release"], games[name+"-trial"]) for name in ("july", "september")}
    check = [game[0] for game in games.values()]
    stock = (all(g["complete"] and g["final_confirmed"] and g["turns"] == 449 for g in check)
             and all(p["score_delta"] >= 0 and p["game_over_delta"] <= 0 for p in pairs.values())
             and sum(p["score_delta"] for p in pairs.values()) >= 3 and sum(p["green_delta"] for p in pairs.values()) > 0)
    fixture = {role: read(fixtures / (role + ".json")) for role in ("installed", "candidate")}
    assert all([g["seed"] for g in games_] == [43153 + 613*i for i in range(8)] for games_ in fixture.values())
    totals = {role: dict(points=sum(x["score"] for x in rows), completed=sum(x["ticks"] == 900 for x in rows),
                         hits=sum(x["hits"] for x in rows), pickups=sum(x["pickups"] for x in rows))
              for role, rows in fixture.items()}
    old, trial = totals["installed"], totals["candidate"]
    transfer = trial["points"] >= old["points"] and trial["completed"] >= old["completed"]
    return dict(games={name: v[0] for name, v in games.items()}, comparisons=pairs, generated=totals,
                stock_gate=stock, generated_gate=transfer, advance=stock and transfer)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("practice_source", type=Path)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("race").add_argument("race", type=Path)
    pair = sub.add_parser("study")
    pair.add_argument("root", type=Path)
    pair.add_argument("fixtures", type=Path)
    args = cli.parse_args()
    sys.path.insert(0, str(args.practice_source.resolve()))
    result = inspect(args.race)[0] if args.command == "race" else study(args.root, args.fixtures)
    print(json.dumps(result, indent=2))
