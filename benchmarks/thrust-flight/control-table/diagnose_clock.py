"""Reconcile the missed circuit turn with two separately clocked stock game replays."""

from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
import shutil

import polars as pl

from score_tables import HERE, FLIGHT, PINS, clock_clean, read, read_circuit

GAME = "asteroid_capitalist"
CLOCK = HERE / "clock"
ROLES = ("released", "trial")


def retain(raw):
    for role in ROLES:
        src = raw / role
        dest = CLOCK / role
        dest.mkdir(parents=True, exist_ok=True)
        for name in ("practice.json", "gga_run_details.json", "submission.parquet"):
            shutil.copyfile(src / name, dest / name)
        for name in ("turns.jsonl", "decision-timings.jsonl"):
            (dest / (name + ".gz")).write_bytes(
                gzip.compress((src / name).read_bytes(), mtime=0)
            )
        for picture in src.glob("*.jpg"):
            shutil.copyfile(picture, dest / picture.name)


def same(a, b):
    common = sorted(a.keys() & b.keys())

    def agrees(f):
        return (a[f]["tool"], a[f]["params"]) == (b[f]["tool"], b[f]["params"])

    return dict(
        shared=len(common),
        matching_pictures=sum(
            a[f]["image_sha256"] == b[f]["image_sha256"] for f in common
        ),
        matching_controls=sum(agrees(f) for f in common),
        first_different_picture=next(
            (f for f in common if a[f]["image_sha256"] != b[f]["image_sha256"]), None
        ),
        first_different_control=next((f for f in common if not agrees(f)), None),
    )


def circuit():
    sources = (FLIGHT / "gate-approach/qualification/stock", HERE / "stock")
    old, new = (
        read_circuit(p, PINS[role])[GAME][0]
        for p, role in zip(sources, ROLES, strict=True)
    )
    before = same(
        {f: r for f, r in old.items() if f <= 384},
        {f: r for f, r in new.items() if f <= 384},
    )
    first = same(old, new)
    return old, dict(
        before=before,
        full=first,
        missing=sorted(old.keys() - new.keys()),
        previous_ms=old[384]["relay_ms"],
        trial_ms=new[384]["relay_ms"],
        reported_on_next_picture=new[392]["previous"],
    )


def clocked(role, old):
    p = CLOCK / role

    def rows(name):
        return [
            json.loads(x)
            for x in gzip.decompress(
                (p / (name + ".jsonl.gz")).read_bytes()
            ).splitlines()
        ]

    turns = rows("turns")
    timings = rows("decision-timings")
    report = read(p / "practice.json")
    (game,) = read(p / "gga_run_details.json")["per_game_results"]
    (saved,) = pl.read_parquet(p / "submission.parquet").to_dicts()
    assert saved == report["gateway_row"] and game["normalized_score"] == saved["score"]
    assert (
        report["notebook_sha256"] == PINS[role]
        and report["practice_date"] == "2026-07-23"
    )
    assert (
        report["seed"] == game["seed"] == 708411611
        and report["game"] == game["game_id"] == GAME
    )
    assert (
        len(turns) == len(timings) == game["cadence_stats"]["replies"] == game["steps"]
    )
    index = {r["frame"]: r for r in turns}
    assert len(index) == len(turns)
    at = {}
    for turn, timing in zip(turns, timings, strict=True):
        frame = turn["frame"]
        assert frame == timing["frame"]
        intervals = timing["intervals"]
        marks = turn["gateway_clock"]
        assert intervals["elapsed_ns"] == marks["reply_ns"] - marks["request_start_ns"]
        assert abs(intervals["elapsed_ns"] - round(turn["relay_ms"] * 1e6)) <= 500
        if frame == 384:
            at = dict(
                relay_ms=turn["relay_ms"],
                participant_ms=round(timing["agent_wall_ns"] / 1e6, 3),
                participant_cpu_ms=round(timing["agent_thread_cpu_ns"] / 1e6, 3),
                intervals=intervals,
                matched_original_picture=turn["image_sha256"]
                == old[frame]["image_sha256"],
                matched_original_control=(turn["tool"], turn["params"])
                == (old[frame]["tool"], old[frame]["params"]),
            )
    acknowledged = all(
        later["previous"].get("ok")
        and later["previous"]["tool"] == earlier["tool"]
        and earlier["frame"]
        < later["previous"]["run_frame"]
        <= later["previous"]["received_frame"]
        <= later["frame"]
        for earlier, later in zip(turns, turns[1:])
    )
    clean = (
        acknowledged
        and clock_clean(game)
        and game["status"] == "ok"
        and game["elapsed_s"] == 30
        and game["picture_stats"]["drawn"] == 600
        and sorted(index) == list(range(4, 600, 4))
        and not game["action_errors"]
        and not any(
            game["cadence_stats"][k]
            for k in ("dropped", "refused", "replaced", "relaunches", "reloads")
        )
    )
    score = report["practice_score"]
    return index, dict(
        clean=clean,
        turns=len(turns),
        frame384=at,
        received_388=388 in index,
        matched_original=same(old, index),
        pictured_score=score["value"],
        unit=score["unit"],
        raw_score=game["score"],
        saved_score=saved["score"],
    )


def diagnose():
    source, original = circuit()
    old, a = clocked("released", source)
    new, b = clocked("trial", source)
    return dict(
        first_stock_circuit=original,
        standalone={"released": a, "trial": b},
        between_standalone_games=same(old, new),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--retain", type=Path)
    args = cli.parse_args()
    if args.retain:
        retain(args.retain)
        (CLOCK / "results.json").write_text(json.dumps(diagnose(), indent=2) + "\n")
    else:
        assert diagnose() == read(CLOCK / "results.json")
