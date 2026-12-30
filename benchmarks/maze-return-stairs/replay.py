"""Recompute maze decisions and visible attempt scores from a play.py recording."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zlib import crc32


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def verify_player(args, practice):
    from notebook_imports import python_cells

    book = args.release / "sdcp-contest.ipynb"
    manifest = read(args.release / "build.json")
    installed = args.run / "notebook"
    assert digest(book) == manifest["notebook"] == practice["notebook_sha256"] == args.pin
    assert read(installed / "listening.json")["notebook_sha256"] == args.pin
    files = {}
    for name, data in python_cells(read(book)):
        assert name not in files, name
        files[name] = sha256(data).hexdigest()
        assert digest(args.release / "modules" / name) == digest(installed / name) == files[name], name
    assert files == manifest["files"] and files["agent.py"] == practice["source_sha256"]


def verify_clock(args, practice, rows):
    import polars as pl
    from dungeon_feedback import accepted
    from practice_grid import decision_grid

    native, = read(args.run / "gga_run_details.json")["per_game_results"]
    cadence = native["cadence_stats"]
    render = native["render_stats"]
    assert native["game_id"] == practice["game"] == "blarglike"
    assert native["seed"] == practice["seed"] == crc32(f'{practice["practice_seed_salt"]}:blarglike'.encode())
    assert native["status"] == "ok" and render.get("wall_capped_s") is practice["wall_capped_s"] is None
    assert native["elapsed_s"] == render["game_s"] == practice["game_s"] == args.seconds
    assert practice["minutes"] * 60 == args.seconds
    assert native["steps"] == cadence["replies"] == practice["steps"] == len(rows) == args.seconds * 5 - 1
    assert practice["last_observation_s"] == rows[-1]["seconds"]
    assert native["action_errors"] == native["dropped"] == render["input_timeouts"] == 0
    assert all(cadence[key] == 0 for key in ("refused", "dropped", "replaced", "reloads", "relaunches"))
    assert practice["agent_errors"] == practice["refused"] == practice["dropped"] == 0
    assert decision_grid(rows) == practice["decision_grid"]
    parquet, = pl.read_parquet(args.run / "submission.parquet").to_dicts()
    assert parquet == practice["gateway_row"] == {"game_id": "blarglike", "score": native["normalized_score"]}
    assert native["score"] == practice["raw_score"]
    before = None
    for frame, row in zip(range(4, 20 * args.seconds, 4), rows, strict=True):
        assert row["frame"] == frame and row["seconds"] == frame / 20, frame
        assert (row["grid_frames"], row["fps"]) == (4, 20) and "agent_error" not in row, frame
        assert row["params"].get("key") == row["key"], frame
        if before is None:
            assert row["previous"] == {}, frame
        else:
            assert accepted(row["previous"], before["tool"], before["frame"], frame), frame
        before = row


def check_picture(reader, row, image):
    from maze_motion import board

    hud, (cells, scene_hud) = reader.read(image)
    frame = row["frame"]
    valid = hud if hud and hud["score"] == hud["nutrients"] * hud["floor"] else None
    assert row.get("hud") == valid, ("HUD", frame)
    readings = reader.readings
    cells = readings.terrain.resolve(readings.terrain_view, cells, scene_hud, frame, 4, row["previous"])
    sample = board(frame, 4, "".join(cells), hud) if scene_hud == hud else None
    assert row["maze_tiles"] == (sample.cells if sample else None), ("tiles", frame)
    return hud


def replay(args, practice, rows, attempts):
    import agent
    from camera_stream import frames
    from gga.protocol import Observation, tools
    from practice_maze_picture import MazePictureReader

    assert Path(agent.__file__).resolve() == (args.run / "notebook/agent.py").resolve()
    registry = read(args.kit / "games.json")["games"]["blarglike"]
    info = {key: registry[key] for key in ("description", "controls", "title", "genre")}
    info.update(game_id="blarglike", width=1600, height=1000, fps=20, grid_frames=4)
    catalog = tools(info["width"], info["height"])
    player = agent.Agent()
    reader = MazePictureReader(agent.DungeonReadings())
    stream = args.run / "decisions.zst"
    replies = Counter()
    total = 0
    for row, image in frames(stream, rows):
        frame = row["frame"]
        total += len(image)
        hud = check_picture(reader, row, image)
        # This route consumes the delivered JPEG, clock, brief and prior receipt.
        # The tile ledger and recomputed counter never enter the observation.
        info["remaining_s"] = round(args.seconds - row["seconds"], 2)
        packet = dict(image=image, frame=frame, elapsed_s=row["seconds"], last_action=row["previous"])
        response = player.step(Observation(**packet, info=info), catalog)
        assert not response.meta.get("error"), frame
        assert (response.tool, response.params) == (row["tool"], row["params"]), ("action", frame)
        replies[response.tool] += 1
        attempts.observe(packet, {"tool": response.tool, "params": response.params}, hud)
    attempts.finish()
    assert sum(replies.values()) == len(rows)
    assert practice["frame_hashes"] == {"frames": len(rows), "jpeg_bytes": total}
    assert read(args.run / "camera.json") == {
        "decisions": len(rows), "jpeg_bytes": total, "stream_bytes": stream.stat().st_size,
    }
    return replies


def verify(args):
    source = args.source or args.kit.parents[2] / "trial/installed"
    cameras = args.bench / "maze-flower-approach/shared-arrow/ten-minutes"
    assert digest(source / "practice_notebook.py") == "9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8"
    assert digest(args.kit / "games.json") == "827e7180e5d774f64913bd7ff774780e4dbacdc776366da9b70768326aa5ec42"
    assert digest(args.kit / "gga/protocol.py") == "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6"
    sys.path[:0] = [str(args.run / "notebook"), str(args.kit), str(source), str(cameras)]
    practice = read(args.run / "practice.json")
    verify_player(args, practice)
    from dungeon_attempts import MazeAttempts, verified_retry_scores
    from gga import scoring
    from practice_notebook import pictured_opening
    from practice_references import game_reference
    from practice_scores import practice_score

    with (args.run / "turns.jsonl").open() as ledger:
        rows = list(map(json.loads, ledger))
    verify_clock(args, practice, rows)
    opening = pictured_opening(args.run, rows)
    assert opening and opening == practice["opening_layout"] and opening["pictured_date"] == practice["practice_date"]
    with TemporaryDirectory() as temp:
        recorder = MazeAttempts(Path(temp))
        replies = replay(args, practice, rows, recorder)
        attempts = recorder.attempts
    assert attempts == practice["maze_attempts"]
    retries = verified_retry_scores(attempts)
    assert retries == practice["maze_retry_scores"] and retries["first_uncertain_attempt"] is None
    for attempt in attempts:
        for role in ("opening", "peak", "depletion"):
            image = attempt[role]
            if image is not None:
                assert digest(args.run / image["image"]) == image["sha256"], image["frame"]
    score = practice_score(practice)
    assert score == practice["practice_score"] and score["evidence"] == "attempt_hud"
    peak = score["picture"]
    best = max((row for row in rows if row.get("hud")), key=lambda row: row["hud"]["score"])
    assert score["value"] == best["hud"]["score"] and peak["sha256"] == best["image_sha256"]
    assert practice["displayed_peak"] == dict(frame=best["frame"], seconds=best["seconds"], **best["hud"])
    registry = read(args.kit / "games.json")["games"]
    reference = game_reference(practice, registry, scoring)
    assert reference["complete"] is True and reference == practice["practice_reference"]
    return dict(
        notebook=args.pin, agent=practice["source_sha256"], seconds=args.seconds, seed=practice["seed"],
        day=opening["pictured_date"], opening=opening["images"], peak=peak,
        normalized_practice=reference["comparisons"]["observed"]["normalized"],
        attempts=[attempt["peak"] for attempt in attempts], restarts=retries["verified_restarts"],
        replies=dict(replies), replayed=sum(replies.values()), pictures=len(rows), receipts=len(rows) - 1,
        missing=practice["decision_grid"]["unobserved_points"], errors=practice["agent_errors"],
        refused=practice["refused"], dropped=practice["dropped"],
        files={name: digest(args.run / name) for name in
               ("decisions.zst", "turns.jsonl", "camera.json", "practice.json", "gga_run_details.json", "submission.parquet")},
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("bench", "kit", "release", "run"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    cli.add_argument("pin")
    cli.add_argument("--seconds", type=int, choices=(240, 600), required=True)
    cli.add_argument("--source", type=lambda value: Path(value).resolve(),
                     help="Installed practice helpers, normally alongside the rebuilt kit")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("run python -I -B with assertions enabled")
    print(json.dumps(verify(cli.parse_args()), indent=2, sort_keys=True, allow_nan=False))
