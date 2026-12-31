"""Verify a first-floor layout when the walls were still being drawn at the first move."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def layout(bench, rows):
    script = bench / "maze-bank-stairs/qualification/collect.py"
    assert sha256(script.read_bytes()).hexdigest() == "f38971cf2acc9ac2263f4d551403a7c4cad4abb59baf9389c22826b271454872"
    return run_path(str(script))["first_floor_pair"](rows)


def settled(bench, folder, rows, day):
    from agent import dungeon_scene
    from dungeon_movement import pictured_hud
    from practice_notebook import pictured_daily_date

    pair = layout(bench, rows)
    start = pair["frames"][0] // 4 - 1
    assert start >= 2
    request, prior, left, right = rows[start - 2:start + 2]
    assert request["tool"] == "press_key" and prior["tool"] == "skip"
    delta = {"ArrowUp": -30, "ArrowDown": 30, "ArrowRight": 1, "ArrowLeft": -1}[request["key"]]
    scenes = []
    for index, row in enumerate((request, prior, left, right)):
        jpeg = (folder / "opening" / f"{row['frame']:05d}.jpg").read_bytes()
        assert sha256(jpeg).hexdigest() == row["image_sha256"]
        assert pictured_daily_date(jpeg) == day
        cells, _ = dungeon_scene(jpeg)
        assert cells.count("@") == cells.count(">") == 1
        assert pictured_hud(jpeg) == dict(floor=1, battery=50 - int(index >= 2),
                                           score=int(index >= 2), nutrients=1)
        if index >= 2:
            assert "".join(cells) == row["maze_tiles"]
        scenes.append("".join(cells))
    assert scenes[0].index("@") == scenes[1].index("@")
    assert scenes[1].index("@") + delta == scenes[2].index("@")
    assert scenes[2] == scenes[3]
    assert scenes[1].replace("@", ".").replace("f", ".") == scenes[2].replace("@", ".").replace("f", ".")
    assert prior["image_sha256"] != left["image_sha256"]
    assert all("".join("#" if c == "#" else "." for c in scene) == pair["walls"] for scene in scenes[1:])
    return dict(pair, pictured_date=day, pre_move=prior["image_sha256"], request=request["key"])


def verify(args):
    audit = run_path(str(args.bench / "maze-return-stairs/replay.py"))
    read, digest = audit["read"], audit["digest"]
    source = args.source or args.kit.parents[2] / "trial/installed"
    cameras = args.bench / "maze-flower-approach/shared-arrow/ten-minutes"
    assert digest(source / "practice_notebook.py") == "9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8"
    assert digest(args.kit / "games.json") == "827e7180e5d774f64913bd7ff774780e4dbacdc776366da9b70768326aa5ec42"
    assert digest(args.kit / "gga/protocol.py") == "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6"
    sys.path[:0] = [str(args.run / "notebook"), str(args.kit), str(source), str(cameras)]
    practice = read(args.run / "practice.json")
    audit["verify_player"](args, practice)
    from dungeon_attempts import MazeAttempts, verified_retry_scores
    from gga import scoring
    from practice_notebook import pictured_opening
    from practice_references import game_reference
    from practice_scores import practice_score

    with (args.run / "turns.jsonl").open() as ledger:
        rows = list(map(json.loads, ledger))
    audit["verify_clock"](args, practice, rows)
    opening = pictured_opening(args.run, rows)
    assert opening is practice["opening_layout"] is None
    opening = settled(args.bench, args.run, rows, practice["practice_date"])
    with TemporaryDirectory() as temp:
        recorder = MazeAttempts(Path(temp))
        replies = audit["replay"](args, practice, rows, recorder)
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
        day=opening["pictured_date"], opening=opening["images"], settled=opening, peak=peak,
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
