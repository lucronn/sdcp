"""Tie the pictured corner, all three thresholds and later requests to the saved SDK turns."""
from argparse import ArgumentParser
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fields import AFFECTED, CANDIDATE, digest, include_pictures, read, recordings, tour


@contextmanager
def cameras(benchmarks, results, group):
    study = benchmarks / "round-entry"
    source = study / group / "rematch"
    directory = results / "fields" / group
    row = read(directory / "result.json")
    assert row["candidate"] == CANDIDATE and row["group"] == group
    original = study / "tour/games" / group / "field"
    assert row["comparison"] == digest(original / "result.json")
    previous = read(original / "result.json")
    assert previous["registration"] == row["registration"] == tour.REGISTRATION
    name = row["attempts"]["r25"][0]["camera"]
    assert name == "r19" and row["pictures"]["first_change"] == 28
    before, after = original / (name + ".tar.xz"), directory / "r26.tar.xz"
    assert digest(before) == previous["added"][name]["sha256"] and digest(after) == row["added"]["sha256"]
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        stage = run_path(str(study / "independent/prepare.py"))["runner"]
        stage(benchmarks, study / "contrast-checks/build.json", work / "engine")
        schema = run_path(str(work / "engine/archive.py"))
        cards = run_path(str(study / "rematches/cameras.py"))["cards"]
        known = recordings.recorded(schema, source, "field", cards(source, "field"), work)
        folders = {}
        for role, file in (("r25", before), ("r26", after)):
            folder = work / role
            recordings.restore(schema, file, known, folder)
            assert all(digest(folder / key) == pin for key, pin in row["players"][role]["evidence"].items())
            if role == "r25":
                include_pictures(known, folder)
            folders[role] = folder
        yield folders, row


def masks(face):
    """Recompute each contrast cut independently from the original crop."""
    from minefield import glyph_shape, printed_digit

    array = np.asarray(face, dtype=np.int16)
    background = np.median([array[y, x] for y in (0, -1) for x in (0, -1)], axis=0)
    difference = np.max(np.abs(array - background), axis=2)
    for fraction in (36, 46, 56):
        ink = difference * 100 >= fraction * difference.max()
        mask = Image.frombytes("L", face.size, ink.tobytes())
        left, top, right, bottom = mask.getbbox()
        center = ((left + right) // 2, (top + bottom) // 2)
        assert mask.getpixel(center) == 0
        ImageDraw.floodfill(mask, center, 2)
        gap = np.asarray(mask) == 2
        report = dict(threshold=fraction, height=bottom - top, hole=int(gap.any(axis=1).sum()),
                      closed=mask.getpixel((0, 0)) == 0, digit=printed_digit(glyph_shape(ink)))
        yield mask, report


def clue(image, grid):
    from agent import slide_number
    from minefield import printed_zero

    left, right = grid.xs[:2]
    top, bottom = grid.ys[:2]
    divisor = 6 if grid.separated else 10
    dx, dy = max(2, (right - left) // divisor), max(2, (bottom - top) // divisor)
    box = [left + dx, top + dy, right - dx, bottom - dy]
    with Image.open(BytesIO(image)) as picture:
        face = picture.convert("RGB").crop(box)
    assert slide_number(face, 3) == 6 and printed_zero(face)
    readings = [report for _, report in masks(face)]
    assert all(r["closed"] and 2 * r["hole"] >= r["height"] for r in readings)
    assert sum(r["digit"] == 0 for r in readings) >= 2
    return dict(jpeg=sha256(image).hexdigest(), box=box, xs=grid.xs, ys=grid.ys, thresholds=readings)


def trace(camera, folder, row):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client
    from minefield import COVERED, UNREAD, forced_squares

    player = Agent()
    clicks = []
    corner = None
    for turn, _, obs, tools, _ in camera(folder, 149, partial(Client.serialize_request, None)):
        observation = Observation(**obs)
        result = player.step(observation, [ToolSpec(**t) for t in tools])
        action = [result.tool, validate(result.tool, result.params, 640, 400)]
        assert action == [turn["tool"], turn["params"]]
        field = player.unfamiliar.minefield
        board, grid = field.board, field.grid
        tick = observation.frame
        if tick == 28:
            corner = clue(observation.image, grid)
            assert corner["jpeg"] == row["photos"]["clue"] and board[0] == 0
        if clicks:
            last = clicks[-1]
            if tick == last["request"] + 4:
                receipt = observation.last_action
                assert receipt["tool"] == "click" and receipt["ok"] and receipt["frame"] == tick
                last["receipt"] = tick
            if board and "read" not in last and board[last["cell"]] >= 0:
                last.update(read=tick, value=board[last["cell"]])
        if result.tool == "click":
            cell = field.pending
            assert grid.center(*divmod(cell, grid.width)) == action[1]
            safe = sorted(forced_squares(board, grid.width)[0]) if board else []
            clicks.append(dict(request=tick, relay_ms=turn["relay_ms"], x=action[1]["x"], y=action[1]["y"],
                               cell=cell, safe=safe))
    assert tick == 596 and corner and sha256(observation.image).hexdigest() == row["photos"]["r26"]
    assert len(clicks) == row["players"]["r26"]["calls"]["click"]
    assert clicks[0]["cell"] == 0 and clicks[1]["request"] == 28
    assert clicks[1]["safe"] == [1, grid.width, grid.width + 1]
    confirmed = sum("read" in click for click in clicks)
    forced = sum(click["cell"] in click["safe"] for click in clicks)
    end = None
    if board:
        end = dict(covered=board.count(COVERED), unread=board.count(UNREAD), read=sum(n >= 0 for n in board))
    return dict(corner=corner, clicks=clicks, confirmed=confirmed, forced=forced, last_board=end)


def explain(benchmarks, results, modules):
    build = read(results / "build.json")
    assert build["notebook"] == CANDIDATE
    assert all(digest(modules / name) == pin for name, pin in build["files"].items())
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    games = {}
    for group in AFFECTED:
        with cameras(benchmarks, results, group) as (folders, row):
            games[group] = trace(camera, folders["r26"], row)
    return dict(notebook=CANDIDATE, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "results", "modules", "kit"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    print(json.dumps(explain(args.benchmarks, args.results, args.modules), indent=2))
