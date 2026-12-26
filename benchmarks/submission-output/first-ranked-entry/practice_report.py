"""Audit ten-minute practice recordings and compare their openings to the Kaggle release."""

import argparse
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median
import tarfile

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "kaggle-save/packed-native"
GAMES = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def score_pictures(ep):
    score = ep["practice_score"]
    if score["picture"]:
        photo = score["picture"]
        require(Path(photo["image"]).name == photo["image"] and photo["score"] == score["value"],
                "Invalid score picture")
        yield photo["frame"], photo["image"], photo["sha256"]
    if score["evidence"] == "continuous_battle_hud":
        interval = ep["cave_survival"]["best_battle_hud_interval"]
        duration = interval["end_s"] - interval["start_s"]
        require(math.isclose(duration, score["value"]) and score["lower_bound"], "Unexpected battle duration")
        for side in ("start", "end"):
            photo = interval["images"][side]
            require(Path(photo["image"]).name == photo["image"], "Invalid battle picture")
            yield interval[side + "_frame"], photo["image"], photo["sha256"]
    if score["evidence"] == "reconciled_earnings_across_lives":
        balances = ep["flight_balance_pictures"]
        legs = ep["flight_earnings"]["legs"]
        require(balances["directory"] == "flight-balances" and len(legs) == len(balances["legs"]),
                "Missing balance records")
        total = 0
        for ledger, pictured in zip(legs, balances["legs"], strict=True):
            require(ledger["reliable"] and ledger["first_s"] == pictured["first_s"]
                    and ledger["last_s"] == pictured["last_s"], "Different flight intervals")
            cash = ledger["result_cash"]
            total += ledger["confirmed_peak"] if cash is None else cash
            for group in pictured["pictures"].values():
                for photo in group:
                    digest = photo["sha256"]
                    require(re.fullmatch(r"[0-9a-f]{64}", digest), "Invalid balance picture digest")
                    yield photo["frame"], f"flight-balances/{digest}.jpg", digest
        require(total == score["value"], "Recorded balances disagree with the earnings total")


def audit_game(folder, game, short_rows, identity, agent):
    ep = read(folder / "practice.json")
    official, = read(folder / "gga_run_details.json")["per_game_results"]
    scoring, = pq.read_table(folder / "submission.parquet").to_pylist()
    receipt = folder / "turns.jsonl.gz"
    raw = gzip.decompress(receipt.read_bytes()) if receipt.is_file() else (folder / "turns.jsonl").read_bytes()
    rows = [json.loads(line) for line in raw.splitlines()]
    frames = [r["frame"] for r in rows]
    require(ep["notebook_sha256"] == identity and ep["source_sha256"] == agent,
            "Unexpected notebook or participant source identity")
    require(ep["game"] == official["game_id"] == scoring["game_id"] == game, "Different game IDs")
    require(ep["minutes"] == 10 and ep["practice_date"] == "2026-07-23", "Unexpected game schedule")
    require(ep["gateway_row"] == scoring and ep["raw_score"] == official["score"]
            and scoring["score"] == official["normalized_score"], "Parquet disagrees with the gateway")
    require(ep["seed"] == official["seed"] and ep["game_s"] == official["render_stats"]["game_s"],
            "The seed or game clock disagrees with the gateway")
    require(len(rows) == ep["steps"] == official["steps"] == official["cadence_stats"]["replies"],
            "Inconsistent reply counts")
    require(ep["refused"] == official["action_errors"] and ep["dropped"] == official["dropped"]
            and ep["agent_errors"] == sum("agent_error" in r for r in rows), "Inconsistent delivery errors")
    machine = {k: official["render_stats"][k] for k in ("browser", "gl_renderer", "cpus")}
    require(all(ep["rendering"][k] == v for k, v in machine.items()), "Renderer metadata does not match")
    require(frames == sorted(set(frames)) and all(r["grid_frames"] == 4 and r["fps"] == 20
            and r["frame"] % 4 == 0 and r["image_bytes"] > 0
            and re.fullmatch(r"[0-9a-f]{64}", r["image_sha256"]) for r in rows),
            "Invalid picture cadence or image digest")
    acked = 0
    for old, new in zip(rows, rows[1:]):
        ack = new["previous"]
        if (ack.get("ok") is True and ack.get("tool") == old["tool"]
                and ack.get("frame") == new["frame"]
                and old["frame"] < ack["run_frame"] <= ack["received_frame"] <= new["frame"]
                and not any(ack.get(k) for k in ("error", "dropped", "replaced", "notice"))):
            acked += 1
    short = {r["frame"]: r for r in short_rows}
    require(list(short) == list(range(4, 600, 4)), "Archived opening is incomplete")
    shared = [r for r in rows if r["frame"] in short]
    score = ep["practice_score"]
    hashes = {r["frame"]: r["image_sha256"] for r in rows}
    pictures = list(score_pictures(ep))
    closing = ep.get("flight_earnings", {}).get("closing_cash")
    if closing:
        pair = closing["pictures"]
        require([p["frame"] for p in pair] == [frames[-1] - 1, frames[-1]]
                and pair[1]["sha256"] == hashes[frames[-1]], "Unexpected final camera pair")
        for photo in pair:
            file = f"closing-cash-{photo['frame']}.jpg"
            require(photo["image"] == file and sha256((folder / file).read_bytes()).hexdigest() == photo["sha256"],
                    "Closing balance picture differs from the camera receipt")
        hashes[pair[0]["frame"]] = pair[0]["sha256"]
    for frame, file, digest in pictures:
        require(sha256((folder / file).read_bytes()).hexdigest() == digest == hashes.get(frame),
                "The score picture does not match the observed frame")
    full = ep["game_s"] == 600 and ep["wall_capped_s"] is None and official["status"] == "ok"
    drawn = official["picture_stats"]["drawn"]
    require(frames and 0 < frames[0] <= frames[-1] <= drawn, "Observation clock exceeds the drawing clock")
    missing = len(set(range(4, drawn, 4)).difference(frames))
    latency = sorted(r["relay_ms"] for r in rows)
    require(all(math.isfinite(ms) and ms >= 0 for ms in latency), "Invalid relay duration")
    return {
        "game_s": ep["game_s"], "wall_capped_s": ep["wall_capped_s"], "completed": full,
        "seed": ep["seed"], "pictures_drawn": drawn,
        "decisions": len(rows), "missing_decision_points": missing,
        "local_relay_ms": {"median": round(median(latency), 3),
                           "p95": latency[math.ceil(.95 * len(latency)) - 1],
                           "max": latency[-1], "over_200_ms": sum(ms > 200 for ms in latency)},
        "verified_next_turn_receipts": acked, "next_turn_receipts_expected": len(rows)-1,
        "callback_errors": ep["agent_errors"], "action_errors": ep["refused"], "dropped": ep["dropped"],
        "input_timeouts": official["render_stats"]["input_timeouts"],
        "opening_matching_pictures": sum(r["image_sha256"] == short[r["frame"]]["image_sha256"] for r in shared),
        "opening_matching_controls": sum((r["tool"], r["params"]) == (short[r["frame"]]["tool"], short[r["frame"]]["params"]) for r in shared),
        "opening_expected": len(short), "turns_sha256": sha256(raw).hexdigest(),
        "practice_score": score, "verified_score_pictures": len(pictures),
        "organizer_reading": ep["gateway_reading"], "parquet_row": scoring,
        "public_reference": ep["practice_reference"]["rule"],
        "renderer": machine,
    }


def report(records, baseline):
    pin = read(PREVIOUS / "archives.json")["files"]["mac-returned-stock.tar.gz"]
    require(sha256(baseline.read_bytes()).hexdigest() == pin["sha256"], "Wrong opening archive")
    identity = read(PREVIOUS / "hosted.json")["returned_sha256"]
    agent = read(PREVIOUS / "package.json")["agent"]
    games = {}
    with tarfile.open(baseline) as archive:
        for game in GAMES:
            turns = archive.extractfile(f"current/{game}/turns.jsonl.gz")
            short = [json.loads(line) for line in gzip.decompress(turns.read()).splitlines()]
            games[game] = audit_game(records / game, game, short, identity, agent)
    return {"returned_notebook": identity, "schedule": "four independent ten-minute practice episodes",
            "opening_archive_sha256": pin["sha256"], "games": games,
            "completed_games": sum(g["completed"] for g in games.values()),
            "total_decisions": sum(g["decisions"] for g in games.values())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("opening_archive", type=Path)
    cli.add_argument("--check", type=Path, help="Require the computed scorecard to match this JSON file")
    args = cli.parse_args()
    recorded = report(args.records, args.opening_archive)
    if args.check:
        require(recorded == read(args.check), "The stored scorecard differs from the game files")
    print(json.dumps(recorded, indent=2))
