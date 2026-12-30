"""Replay delivered pictures in an interrupted run. This path cannot qualify a player."""

import json
import sys
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import itertools

from replay import digest, read, replay, verify_player
from returns import read as turns


def inspect(args):
    sys.path[:0] = [
        str(args.run / "notebook"),
        str(args.kit),
        str(args.source),
        str(args.bench / "maze-flower-approach/shared-arrow/ten-minutes"),
    ]
    from dungeon_attempts import MazeAttempts, verified_retry_scores
    from dungeon_feedback import accepted
    from practice_grid import decision_grid
    from practice_scores import practice_score

    record = read(args.run / "practice.json")
    verify_player(args, record)
    assert record["practice_reference"]["complete"] is False
    assert record["game"] == "blarglike" and record["game_s"] == args.seconds == 600
    rows = turns(args.run)
    present = [row["frame"] for row in rows]
    schedule = range(4, args.seconds * 20, 4)
    assert present == sorted(set(present)) and set(present) < set(schedule)
    missing = sorted(set(schedule) - set(present))
    assert decision_grid(rows) == record["decision_grid"]
    assert len(missing) == record["decision_grid"]["unobserved_points"]
    assert rows[0]["previous"] == {}
    for a, b in itertools.pairwise(rows):
        assert accepted(b["previous"], a["tool"], a["frame"], b["frame"])
    with TemporaryDirectory() as temp:
        recorder = MazeAttempts(Path(temp))
        replies = replay(args, record, rows, recorder)
        attempts = recorder.attempts
    assert attempts == record["maze_attempts"]
    retries = verified_retry_scores(attempts)
    assert retries == record["maze_retry_scores"] and retries["first_uncertain_attempt"] is None
    score = practice_score(record)
    assert score == record["practice_score"] and score["evidence"] == "attempt_hud"
    peak = score["picture"]
    assert digest(args.run / peak["image"]) == peak["sha256"]
    return {
        "eligible": False,
        "missing_frames": missing,
        "notebook": args.pin,
        "seconds": args.seconds,
        "day": record["practice_date"],
        "seed": record["seed"],
        "opening": record["opening_layout"]["images"],
        "peak": peak,
        "attempts": [a["peak"] for a in attempts],
        "restarts": retries["verified_restarts"],
        "replies": dict(replies),
        "replayed": sum(replies.values()),
        "pictures": len(rows),
        "receipts": len(rows) - 1,
        "missing": len(missing),
        "files": {
            name: digest(args.run / name)
            for name in (
                "decisions.zst",
                "turns.jsonl",
                "camera.json",
                "practice.json",
                "gga_run_details.json",
            )
        },
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("bench", "kit", "source", "release", "run"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("run python -I -B with assertions enabled")
    cli.set_defaults(seconds=600)
    print(json.dumps(inspect(cli.parse_args()), indent=2, sort_keys=True, allow_nan=False))
