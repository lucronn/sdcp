"""Replay the first seven real decisions and vary delivery, stability and clue ink."""
from argparse import ArgumentParser
from copy import deepcopy
from functools import partial
from hashlib import sha256
from io import BytesIO
from itertools import islice
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
FIELDS = ("transfer", "meaning")
NEGATIVES = ("missing", "refused", "late", "held", "one_reading", "covered", "incomplete", "stale")


def opening(benchmarks, group):
    from gga.protocol import Observation, ToolSpec
    from kaggle_evaluation.core.relay import Client
    import recordings
    import scores
    import tour

    study = benchmarks / "round-entry"
    register = study / "tour/registration.json"
    assert tour.digest(register) == tour.REGISTRATION
    source = study / group / "rematch"
    for file, pin in tour.read(register)["sets"][group]["files"].items():
        assert tour.digest(source / file) == pin
    root = study / "tour/games" / group / "field"
    original = tour.read(source / "results.json")["games"]["field"]
    row = scores.check_game(root, group, "field", original)
    camera = row["players"]["r24"]["camera"]
    assert camera == "r19" and row["players"]["r24"]["score"] == 1
    stage = run_path(str(study / "independent/prepare.py"))["runner"]
    reader = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    cards = run_path(str(study / "rematches/cameras.py"))["cards"]
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        stage(benchmarks, study / "contrast-checks/build.json", work / "engine")
        schema = run_path(str(work / "engine/archive.py"))
        known = recordings.recorded(schema, source, "field", cards(source, "field"), work)
        folder = work / camera
        recordings.restore(schema, root / (camera + ".tar.xz"), known, folder)
        for name, pin in row["added"][camera]["evidence"].items():
            assert tour.digest(folder / name) == pin
        stream = reader(folder, 149, partial(Client.serialize_request, None))
        turns = []
        for record, _, packet, tools, _ in islice(stream, 7):
            assert packet["frame"] == record["frame"] == 4 * (len(turns) + 1)
            turns.append((Observation(**packet), [ToolSpec(**t) for t in tools],
                          [record["tool"], record["params"]]))
        assert len(turns) == 7
        return turns


def alter(source, mode):
    turns = deepcopy(source)
    click = turns[4][0]
    last = turns[6][0]
    if mode == "missing":
        click.last_action = {}
    elif mode == "refused":
        click.last_action["ok"] = False
    elif mode == "late":
        click.last_action["run_frame"] = click.frame + 1
    elif mode == "held":
        last.held["buttons"] = ["left"]
    elif mode in ("one_reading", "covered"):
        obs = turns[5][0] if mode == "one_reading" else last
        obs.image = click.image
        obs.frames = [(t, click.image) for t, _ in obs.frames]
    elif mode == "incomplete":
        last.frames = last.frames[1:]
    elif mode == "stale":
        turns[6] = deepcopy(turns[5])
    else:
        raise ValueError(mode)
    return turns


def play(player, turns):
    from gga.protocol import validate
    from minefield import forced_squares

    actions = []
    for obs, tools, expected in turns:
        result = player.step(obs, tools)
        action = [result.tool, validate(result.tool, result.params, 640, 400)]
        if len(actions) < 6:
            assert action == expected, (obs.frame, action, expected)
        actions.append(action)
    state = player.unfamiliar.minefield
    safe = forced_squares(state.board, state.grid.width)[0] if state.board else set()
    return dict(actions=actions, clue=state.board[0] if state.board else None,
                width=state.grid.width, safe=sorted(safe), pending=state.pending,
                first=state.grid.center(0, 0), next=state.grid.center(0, 1))


def controls(source, previous):
    from agent import Agent

    original = play(Agent(), source)
    last = original["actions"][-1]
    width = original["width"]
    assert original["actions"][3] == ["click", original["first"]]
    assert source[4][0].last_action["ok"] and source[4][0].last_action["tool"] == "click"
    if previous:
        assert original["clue"] == 6 and not original["safe"]
        assert last == source[-1][2] == ["skip", {}]
    else:
        assert original["clue"] == 0 and original["safe"] == [1, width, width + 1]
        assert last == ["click", original["next"]] and original["pending"] == 1
    player = Agent()
    for mode in NEGATIVES:
        result = play(player, alter(source, mode))
        assert result["actions"][-1] == ["skip", {}], (mode, result)
    assert play(player, source) == original
    frames = {obs.frame: sha256(obs.image).hexdigest() for obs, _, _ in source}
    return dict(pictures=frames, accepted=source[4][0].last_action["run_frame"],
                **original, held_back=NEGATIVES, reset=True)


def changed_tile(previous):
    from agent import slide_number
    from minefield import COVERED, UNREAD, Grid, TileReadings, forced_squares, read_cells

    saved = TileReadings()
    source = run_path(str(HERE / "render.py"))["tiles"](26)
    values = {}
    for i, label, separated, data in source:
        if i:
            break
        with Image.open(BytesIO(data)) as image:
            gray = np.asarray(image.convert("L"), dtype=np.int16)
            grid = Grid((0, image.width), (0, image.height), separated)
            expected = read_cells(grid, image, gray, slide_number)
            assert read_cells(grid, image, gray, slide_number, saved) == expected
            assert read_cells(grid, image, gray, slide_number, saved) == expected
            values[label], = expected
    assert values["0"] in ((UNREAD, 6, 8) if previous else (0,))
    assert all(values[str(n)] == n for n in range(1, 9))
    assert values["clipped"] != 0 and values["gap"] != 0
    assert forced_squares((0, 1, COVERED, COVERED), 2) == (set(), set())
    return values


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "benchmarks"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument("--previous", action="store_true")
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(args.benchmarks / "round-entry/tour")]
    pin = sha256((args.modules / "minefield.py").read_bytes()).hexdigest()
    games = {name: controls(opening(args.benchmarks, name), args.previous) for name in FIELDS}
    print(json.dumps(dict(minefield=pin, games=games, cache=changed_tile(args.previous)), indent=2))
