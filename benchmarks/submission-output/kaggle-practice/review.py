"""Verify the public-game practice against the original Kaggle output and camera records."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(BENCHMARKS / "racing-health/car-ink-bounds/stock-linux"),
                str(BENCHMARKS / "pictured-minefield/responsive-grid/stock-clock")]
from cadence import analyze as delivery_counts
from clock_budget import game_budget
from submission_output import audit_file

GAMES = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")


def read(path):
    return json.loads(path.read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def retained_pictures(folder, turns):
    sampled = {t["frame"]: t for t in turns if (t["frame"] <= 240 and t["frame"] % 8 == 0)
               or t["frame"] % 600 == 0}
    photos = {int(p.stem): p for p in (folder / "camera").glob("*.jpg")}
    require(photos.keys() <= sampled.keys(), f"Unexpected {folder.name} camera sample")
    for frame, photo in photos.items():
        row = sampled[frame]
        data = photo.read_bytes()
        require(sha256(data).hexdigest() == row["image_sha256"] and len(data) == row["image_bytes"],
                f"Camera file differs from recorded observation {folder.name}/{frame}")
    return {"verified_samples": len(photos), "missing_samples": len(sampled) - len(photos),
            "pictured_seconds": [sampled[k]["seconds"] for k in sorted(photos)]}


def verify_progress(folder, turns, game, attempt):
    expected = {}
    for turn in turns:
        expected.setdefault(int(turn["seconds"] // 60), turn)
    entries = [json.loads(line) for line in (folder / "progress.jsonl").read_text().splitlines()]
    require(len(entries) == len(expected), "Missing or duplicate minute receipt")
    for entry, turn in zip(entries, expected.values(), strict=True):
        require(entry["game"] == game and entry["attempt"] == attempt and entry["frame"] == turn["frame"]
                and entry["seconds"] == turn["seconds"] and entry["sha256"] == turn["image_sha256"],
                "Minute receipt differs from its original turn")
        path = (folder / entry["image"]).resolve()
        require(path.is_relative_to(folder.resolve()) and path.suffix == ".jpg", "Unexpected minute picture path")
        require(sha256(path.read_bytes()).hexdigest() == entry["sha256"], "Minute picture digest differs")
    return entries


def cameras(folder, steps, *, turns=None):
    if turns is None:
        turns = [json.loads(line) for line in (folder / "turns.jsonl").read_text().splitlines()]
    require(len(turns) == steps, f"{folder.name} has {len(turns)} observations for {steps} callbacks")
    frames = [t["frame"] for t in turns]
    require(frames == sorted(set(frames)), "Duplicate or unordered camera frames")
    pictures = retained_pictures(folder, turns)
    require(not pictures["missing_samples"], f"Missing {folder.name} camera samples")
    timings = sorted(t["relay_ms"] for t in turns)
    require(timings and all(math.isfinite(t) and t >= 0 for t in timings), "Missing or invalid reply time")
    return {**pictures, "first_s": turns[0]["seconds"], "last_s": turns[-1]["seconds"],
            "request_to_reply_ms": {"median": round(median(timings), 3), "p95": timings[math.ceil(.95 * len(timings)) - 1]}}


def unfinished_attempts(circuit, game):
    attempts = []
    first = circuit / "games" / game
    for attempt, folder in enumerate((first, first / "retry"), start=1):
        log = folder / "turns.jsonl"
        if not log.is_file():
            continue
        # The recorder terminates each finished row with a newline.
        raw = log.read_bytes()
        complete, _, tail = raw.rpartition(b"\n")
        turns = [json.loads(line) for line in complete.splitlines()]
        frames = [t["frame"] for t in turns]
        require(frames == sorted(set(frames)), "Duplicate or unordered partial observations")
        attempts.append({"attempt": attempt, "callback_rows": len(turns),
                         "last_observed_s": turns[-1]["seconds"] if turns else None,
                         "unfinished_row_bytes": len(tail), **retained_pictures(folder, turns)})
    return attempts


def clocks(row, episode, clean):
    render = episode.get("render_stats") or {}
    cadence = episode.get("cadence_stats") or {}
    problems = list(row["problems"])
    frames = (episode.get("picture_stats") or {}).get("drawn")
    replies, refused, skips = (cadence.get(k) for k in ("replies", "refused", "skipped"))
    applied = None
    if all(type(x) is int and x >= 0 for x in (replies, refused, skips)) and skips + refused <= replies:
        applied = replies - refused
    if frames != 12000:
        problems.append("fewer than 12,000 drawn frames or missing count")
    if applied is None or applied * 100 < 99 * row["scheduled"]:
        problems.append("fewer than 99% of all scheduled replies applied")
    if any(cadence.get(k) != 0 for k in ("replaced", "reloads", "relaunches")) or render.get("input_timeouts") != 0:
        problems.append("input replacement, timeout, restart, reload or missing counter")
    if "first_attempt" in episode or "replay" in episode or episode.get("crashed_twice"):
        problems.append("organizer recorded a crash or replay")
    if not clean:
        problems.append("participant log did not confirm one clean agent")
    delivery = budget = None
    if render.get("wall_s") == 840:
        budget = game_budget(render, row["expected_s"])
        if applied is not None and row["played_grid_points"] is not None and "lag" in cadence and "behind" in cadence:
            delivery = delivery_counts({"per_game_results": [episode]})[row["game_id"]]
            require(delivery["applied"] + delivery["unfilled_at_end"] + delivery["scheduled_after_end"] == row["scheduled"],
                    "Applied, unfilled and unreachable replies did not account for the schedule")
    return dict(game=row["game_id"], seconds=row["rendered_s"], seconds_limit=row["expected_s"],
                drawn=frames, applied=applied, scheduled=row["scheduled"], legal_skips=skips,
                steps=row["steps"], refused=refused, dropped=row["dropped"], action_errors=row["action_errors"],
                cadence_dropped=row["cadence_dropped"], input_timeouts=render.get("input_timeouts"),
                relaunches=cadence.get("relaunches"), replaced=cadence.get("replaced"), reloads=cadence.get("reloads"),
                raw_score=row.get("raw_score"), score_reading=row["reading"], parquet_score=row["file_score"],
                wall_capped_s=row["wall_capped_s"], seed=episode.get("seed"), problems=problems,
                delivery=delivery, clock_budget=budget)


def inspect(folder, record, kernel):
    machine = read(folder / "machine.json")
    require(all(record.get(k) == v for k, v in machine.items()), "Machine and archive receipts differ")
    require(machine["notebook"] == kernel["notebook"] and machine["source"] == kernel["source"],
            "Hosted selection differs from the checked release")
    result = {"version": kernel["version"], "selected": machine["selected"], "notebook": machine["notebook"],
              "source": machine["source"], "archive_sha256": record["archive_sha256"],
              "archive_bytes": record["archive_bytes"], "machine": machine, "games": [], "qualified_games": 0}
    circuit = folder / "circuit"
    if not (circuit / "gga_run_details.json").is_file() or not (circuit / "submission.parquet").is_file():
        result["missing_outputs"] = [name for name in ("gga_run_details.json", "submission.parquet")
                                     if not (circuit / name).is_file()]
        result["observed_attempts"] = {game: attempts for game in GAMES
                                       if (attempts := unfinished_attempts(circuit, game))}
        result["result"] = "no complete organizer output"
        return result
    registry = HERE.parent / "public-roster/games.json"
    audit = audit_file(circuit / "submission.parquet", registry=registry, participant_log=circuit / "notebook/server.log")
    require({g["game_id"] for g in audit["games"]} == set(GAMES) and not audit["unexpected_games"],
            "Unexpected registered games")
    require(machine.get("kit_files") == 102 and machine.get("schedule") == {}, "Kit or stock schedule unverified")
    require(machine.get("agent") == kernel["agent"], "Saved participant differs from release")
    result["participant"] = audit["participant"]
    expected_helpers = kernel["native_helpers"]
    helpers_match = bool(expected_helpers) and sorted(machine.get("helpers", [])) == sorted(expected_helpers)
    episodes = {e["game_id"]: e for e in read(circuit / "gga_run_details.json")["per_game_results"]}
    witnessed = {}
    if (circuit / "practice.json").is_file():
        practice = read(circuit / "practice.json")
        require(practice["notebook_sha256"] == kernel["notebook"] and practice["source_sha256"] == kernel["agent"],
                "Participant recorder has a different source")
        witnessed = {r["game"]: r for r in practice["episodes"]}
    for row in audit["games"]:
        game = row["game_id"]
        episode = episodes.get(game, {})
        measurement = clocks(row, episode, audit["participant"]["clean"])
        problems = measurement["problems"]
        if not helpers_match:
            problems.append("participant did not build the release's full set of native helpers")
        receipt = witnessed.get(game)
        if receipt is None:
            problems.append("missing per-game practice receipt")
            measurement["observed_attempts"] = unfinished_attempts(circuit, game)
        else:
            game_dir = circuit / receipt["evidence_directory"]
            require(game_dir.is_relative_to(circuit) and game_dir.resolve().is_relative_to(circuit.resolve()),
                    "Game evidence must be inside the recording")
            require(receipt == read(game_dir / "practice.json") and receipt["seed"] == episode["seed"] and
                    receipt["game_s"] == row["rendered_s"] and receipt["steps"] == row["steps"],
                    "Per-game receipt differs from organizer output")
            if receipt["agent_errors"] != 0:
                problems.append("camera observer recorded a participant error")
            turns = [json.loads(line) for line in (game_dir / "turns.jsonl").read_text().splitlines()]
            measurement["camera"] = cameras(game_dir, receipt["steps"], turns=turns)
            if machine.get("minute_receipts") or (game_dir / "progress.jsonl").is_file():
                attempt = 2 if receipt["evidence_directory"].endswith("/retry") else 1
                measurement["minute_receipts"] = verify_progress(game_dir, turns, game, attempt)
            measurement["practice_score"] = receipt["practice_score"]
            measurement["rendering"] = receipt["rendering"]
        measurement["qualifies"] = not problems
        result["games"].append(measurement)
    result["qualified_games"] = sum(g["qualifies"] for g in result["games"])
    result["result"] = "four verified games" if result["qualified_games"] == 4 else "incomplete schedule"
    return result


def review(directory, kernel):
    record = read(directory / "practice-record.json")
    archive = directory / "public-games.tar.gz"
    require(sha256(archive.read_bytes()).hexdigest() == record["archive_sha256"] and
            archive.stat().st_size == record["archive_bytes"], "Downloaded archive failed its digest or size check")
    with TemporaryDirectory() as tmp:
        with tarfile.open(archive) as source:
            require(all(m.isfile() for m in source.getmembers()), "Expected only regular evidence files")
            source.extractall(tmp, filter="data")
        return inspect(Path(tmp), record, kernel)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("download", type=Path)
    parser.add_argument("kernel", type=Path, help="Checked version with release, source, notebook and agent hashes")
    args = parser.parse_args()
    print(json.dumps(review(args.download, read(args.kernel)), indent=2, allow_nan=False))
