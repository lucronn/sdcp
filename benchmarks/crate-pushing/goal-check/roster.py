"""Compare the complete receipts, controls, screen digests and displayed scores of both public circuits."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil

import polars as pl

HERE = Path(__file__).resolve().parent
GAMES = ["off_line", "blarglike", "cavebots", "asteroid_capitalist"]


def read(path):
    return json.loads(path.read_bytes())


def retain(run, role):
    retain_circuit(run, HERE / "public-games" / role, read(HERE.parent / "identity.json")[role])


def retain_circuit(run, target, identity):
    practice = read(run / "practice.json")
    assert practice["notebook_sha256"] == identity
    target.mkdir(parents=True, exist_ok=True)
    for name in ("practice.json", "gga_run_details.json", "submission.parquet"):
        shutil.copyfile(run / name, target / name)
    assert (
        sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
        == practice["source_sha256"]
    )
    for game in GAMES:
        folder = run / "games" / game
        dest = target / game
        dest.mkdir(exist_ok=True)
        (dest / "turns.jsonl.gz").write_bytes(
            gzip.compress((folder / "turns.jsonl").read_bytes(), mtime=0)
        )
        for jpeg in folder.glob("*.jpg"):
            shutil.copyfile(jpeg, dest / jpeg.name)


def load(role):
    return read_circuit(HERE / "public-games" / role, read(HERE.parent / "identity.json")[role])


def read_circuit(target, identity, *, raw=False, practice_date="2026-07-23"):
    practice = read(target / "practice.json")
    official = read(target / "gga_run_details.json")["per_game_results"]
    parquet = pl.read_parquet(target / "submission.parquet").to_dicts()
    assert practice["notebook_sha256"] == identity
    assert practice["practice_date"] == practice_date and practice["game_order"] == GAMES
    games = {}
    for game, episode, record, line in zip(
        GAMES, practice["episodes"], official, parquet, strict=True
    ):
        assert game == episode["game"] == record["game_id"] == line["game_id"]
        assert (
            episode["notebook_sha256"] == practice["notebook_sha256"]
            and episode["gateway_row"] == line
            and record["normalized_score"] == line["score"]
        )
        folder = target / "games" / game if raw else target / game
        if raw:
            turns = (folder / "turns.jsonl").read_bytes()
        else:
            turns = gzip.decompress((folder / "turns.jsonl.gz").read_bytes())
        rows = [json.loads(line) for line in turns.splitlines()]
        assert (
            len(rows)
            == episode["steps"]
            == record["cadence_stats"]["replies"]
            == record["steps"]
        )
        assert episode["seed"] == record["seed"]
        score = episode["practice_score"]
        if score["picture"]:
            photo = score["picture"]
            assert (
                sha256((folder / photo["image"]).read_bytes()).hexdigest()
                == photo["sha256"]
            )
        clean = (
            [r["frame"] for r in rows] == list(range(4, 600, 4))
            and episode["game_s"] == 30
            and episode["wall_capped_s"] is None
            and record["status"] == "ok"
            and not record["dropped"]
            and not episode["agent_errors"]
            and not record["action_errors"]
            and not any(
                record["cadence_stats"][k]
                for k in ("dropped", "replaced", "refused", "relaunches", "reloads")
            )
        )
        assert all(
            re.fullmatch(r"[0-9a-f]{64}", r["image_sha256"]) and r["image_bytes"] > 0
            for r in rows
        )
        for old, new in zip(rows, rows[1:]):
            ack = new["previous"]
            clean = clean and (
                ack.get("ok") is True
                and ack["tool"] == old["tool"]
                and ack["frame"] == new["frame"]
                and old["frame"]
                < ack["run_frame"]
                <= ack["received_frame"]
                <= new["frame"]
                and not any(
                    ack.get(k) for k in ("error", "dropped", "replaced", "notice")
                )
            )
        games[game] = (
            {r["frame"]: r for r in rows},
            dict(
                turns=len(rows),
                clean=clean,
                seed=episode["seed"],
                value=score["value"],
                unit=score["unit"],
                evidence=score["evidence"],
                lower_bound=score["lower_bound"],
                organizer_score=record["score"],
                normalized_score=line["score"],
            ),
        )
    return games


def report():
    return compare_circuits(load("installed"), load("trial"))


def compare_circuits(a, b):
    out = {}
    for game in GAMES:
        x, left = a[game]
        y, right = b[game]
        shared = x.keys() & y.keys()
        pictures = sum(x[f]["image_sha256"] == y[f]["image_sha256"] for f in shared)
        controls = sum(
            (x[f]["tool"], x[f]["params"]) == (y[f]["tool"], y[f]["params"])
            for f in shared
        )
        out[game] = dict(
            installed=left,
            trial=right,
            matching_pictures=pictures,
            matching_controls=controls,
            qualifies=(
                left == right
                and left["clean"]
                and left["value"] is not None
                and bool(left["unit"])
                and pictures == controls == 149
            ),
        )
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--retain", type=Path)
    cli.add_argument("--role", choices=["installed", "trial"])
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.retain:
        if not args.role:
            cli.error("--role identifies the retained notebook")
        retain(args.retain, args.role)
    else:
        outcome = report()
        if args.check:
            assert outcome == read(HERE / "public-games.json")
        print(json.dumps(outcome, indent=2))
