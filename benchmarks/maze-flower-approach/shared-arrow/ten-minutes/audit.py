"""Read a full practice clock from its original camera, receipts and organizer output."""

import argparse
import gzip
import json
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from camera_stream import frames

HERE = Path(__file__).resolve().parent
SECONDS = 600
DAY = "2033-10-17"


def read(path):
    return json.loads(path.read_bytes())


def ledger(folder):
    plain = folder / "turns.jsonl"
    if plain.exists():
        with plain.open() as source:
            return list(map(json.loads, source))
    with gzip.open(folder / "turns.jsonl.gz", "rt") as source:
        return list(map(json.loads, source))


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def best(rows):
    peak = max((row for row in rows if row.get("hud")), key=lambda row: row["hud"]["score"])
    return {
        "frame": peak["frame"],
        "seconds": peak["seconds"],
        "sha256": peak["image_sha256"],
        **peak["hud"],
    }


def audit(role, installed, kit, folder, output, *, expected_seconds=SECONDS, day=DAY, pins=None,
          opening_reader=None):
    sys.path[:0] = [str(installed), str(kit), str(HERE.parent)]
    from hashlib import sha256

    import polars as pl
    from dungeon_attempts import MazeAttempts, verified_retry_scores
    from practice_maze_picture import MazePictureReader
    from practice_notebook import pictured_daily_date
    from replay import replay_decisions

    rows = ledger(folder)
    receipt = read(folder / "practice.json")
    (native,) = read(folder / "gga_run_details.json")["per_game_results"]
    if pins is None:
        pins = read(HERE.parent / ("release.json" if role == "parent" else "package.json"))
    assert native["game_id"] == receipt["game"] == "blarglike"
    assert native["seed"] == receipt["seed"]
    assert receipt["practice_date"] == day and receipt["minutes"] == expected_seconds / 60
    assert receipt["steps"] == native["steps"] == len(rows)
    assert receipt["notebook_sha256"] == pins["notebook"]
    assert receipt["source_sha256"] == sha256((installed / "agent.py").read_bytes()).hexdigest()
    if "agent" in pins:
        assert receipt["source_sha256"] == pins["agent"]
    (parquet,) = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert parquet == receipt["gateway_row"] and native["score"] == receipt["raw_score"]

    layout = receipt["opening_layout"]
    if layout is None and opening_reader is not None:
        layout = opening_reader(folder, rows)
    if layout is None:
        raise ValueError("No camera-backed opening layout")
    assert len(layout["frames"]) == len(layout["images"]) == 2 and layout["pictured_date"] == day
    date_frames = dict(zip(layout["frames"], layout["images"], strict=True))
    peak, ending = best(rows), next(row for row in reversed(rows) if row.get("hud"))
    evidence_frames = {*date_frames, peak["frame"], ending["frame"]}
    output.mkdir(parents=True, exist_ok=True)
    saved = {}
    jpeg_bytes = 0
    reader = MazePictureReader()
    with TemporaryDirectory() as scratch:
        attempts = MazeAttempts(Path(scratch))

        def checked_pictures():
            nonlocal jpeg_bytes
            for row, raw in frames(folder / "decisions.zst", rows):
                frame = row["frame"]
                assert (
                    frame % 4 == 0 and 0 < frame < expected_seconds * 20 and row["seconds"] == frame / 20
                )
                assert (row["grid_frames"], row["fps"]) == (4, 20)
                hud, _ = reader.read(raw)
                valid_hud = hud if hud and hud["score"] == hud["nutrients"] * hud["floor"] else None
                assert row.get("hud") == valid_hud, f"Camera and ledger disagree at {frame}"
                packet = {
                    "frame": frame,
                    "elapsed_s": row["seconds"],
                    "last_action": row["previous"],
                    "image": raw,
                }
                reply = {
                    "tool": row["tool"],
                    "params": row["params"],
                    "meta": {"error": row.get("agent_error")},
                }
                attempts.observe(packet, reply, hud)
                if frame in date_frames:
                    assert pictured_daily_date(raw) == day and row["image_sha256"] == date_frames[frame]
                if frame in evidence_frames:
                    name = f"{frame:05d}.jpg"
                    (output / name).write_bytes(raw)
                    saved[frame] = name
                jpeg_bytes += len(raw)
                yield row, raw

        registry = read(kit / "games.json")["games"]["blarglike"]
        events = replay_decisions(checked_pictures(), registry, expected_seconds,
                                  allow_tied_paths=pins.get("allow_tied_paths") is True)
        attempts.finish()
        assert len(saved) == len(evidence_frames)
        assert attempts.attempts == receipt["maze_attempts"]
        retry = verified_retry_scores(attempts.attempts)
        assert retry == receipt["maze_retry_scores"]
        assert (
            max(attempt["peak"]["score"] for attempt in attempts.attempts if attempt["peak"])
            == peak["score"]
        )

    assert events["matched_turns"] == len(rows)
    assert receipt["practice_score"]["value"] == peak["score"]
    assert receipt["practice_score"]["picture"]["sha256"] == peak["sha256"]
    published_stream = read(folder / "camera.json")
    assert published_stream == {
        "decisions": len(rows),
        "jpeg_bytes": jpeg_bytes,
        "stream_bytes": (folder / "decisions.zst").stat().st_size,
    }
    seen = {row["frame"] for row in rows}
    missing = sorted(set(range(4, expected_seconds * 20, 4)) - seen)
    cadence = native["cadence_stats"]
    assert (
        native["elapsed_s"] == receipt["game_s"] and receipt["last_observation_s"] == rows[-1]["seconds"]
    )
    assert (
        native["action_errors"] == receipt["agent_errors"] and cadence["refused"] == receipt["refused"]
    )
    assert native["dropped"] == receipt["dropped"] == cadence["dropped"]
    clean = not any([native["action_errors"], cadence["refused"], cadence["dropped"]])
    complete = (
        native["status"] == "ok"
        and native["elapsed_s"] == expected_seconds
        and receipt["wall_capped_s"] is None
    )
    outcomes = Counter(event.get("outcome", "unfinished") for event in events["pairs"])
    result = {
        "role": role,
        "notebook": receipt["notebook_sha256"],
        "agent": receipt["source_sha256"],
        "pictured_date": day,
        "seed": receipt["seed"],
        "opening": layout,
        "organizer_status": native["status"],
        "game_s": native["elapsed_s"],
        "last_observation_s": rows[-1]["seconds"],
        "clock_complete": complete,
        "clean_inputs": clean,
        "decision_slots": expected_seconds * 5 - 1,
        "delivered": len(rows),
        "missing_frames": missing,
        "action_errors": native["action_errors"],
        "refused": cadence["refused"],
        "replaced": cadence["replaced"],
        "dropped": native["dropped"],
        "pictured_peak": peak,
        "peak_image": saved[peak["frame"]],
        "ending_hud": ending["hud"],
        "ending_hud_frame": ending["frame"],
        "ending_image": saved[ending["frame"]],
        "gateway_row": parquet,
        "raw_score": native["score"],
        "wall_capped_s": receipt["wall_capped_s"],
        "attempts": [
            {k: a[k] for k in ("ordinal", "origin", "status", "opening", "peak", "depletion", "restart")}
            for a in receipt["maze_attempts"]
        ],
        "verified_restarts": retry["verified_restarts"],
        "first_uncertain_attempt": retry["first_uncertain_attempt"],
        "storage": published_stream,
        "jpeg_bytes_after_existing_opening": sum(
            row["image_bytes"] for row in rows if row["seconds"] > 12
        ),
        "matched_actions": events["matched_turns"],
        "early_arrows": dict(outcomes),
        "clock_cuts": {
            str(end): best(row for row in rows if row["seconds"] < end)
            for end in (45, 120, 300, 600)
            if end <= expected_seconds
        },
    }
    save(output / "pairs.json", events["pairs"])
    save(output / "audit.json", result)
    print(
        role,
        "peak",
        peak["score"],
        "at",
        peak["seconds"],
        "decisions",
        len(rows),
        "early arrows",
        dict(outcomes),
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("trial", "parent"))
    for name in ("installed", "kit", "folder", "output"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    audit(args.role, args.installed, args.kit, args.folder, args.output)
