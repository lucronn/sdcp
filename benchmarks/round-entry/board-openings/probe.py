"""Measure the two stalled openings and stop each replay at its first new move."""
from argparse import ArgumentParser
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


ENTER = ["press_key", {"key": "Enter"}]
WAIT = ["skip", {}]


def opening(benchmarks, group, game, take=4, override=None):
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
    root = study / "tour/games" / group / game
    original = tour.read(source / "results.json")["games"][game]
    row = scores.check_game(root, group, game, original)
    camera = override or row["players"]["r24"]["camera"]
    stage = run_path(str(study / "independent/prepare.py"))["runner"]
    reader = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    cards = run_path(str(study / "rematches/cameras.py"))["cards"]
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        stage(benchmarks, study / "contrast-checks/build.json", work / "engine")
        schema = run_path(str(work / "engine/archive.py"))
        known = recordings.recorded(schema, source, game, cards(source, game), work)
        if camera in row["added"]:
            folder = work / camera
            recordings.restore(schema, root / (camera + ".tar.xz"), known, folder)
            for name, pin in row["added"][camera]["evidence"].items():
                assert tour.digest(folder / name) == pin
        else:
            folder = work / "pairs" / (game + "-" + camera)
        stream = reader(folder, 149, partial(Client.serialize_request, None))
        turns = []
        for record, _, packet, tools, _ in islice(stream, take):
            assert packet["frame"] == record["frame"] == 4 * (len(turns) + 1)
            turns.append((Observation(**packet), [ToolSpec(**t) for t in tools],
                          [record["tool"], record["params"]]))
        assert len(turns) == take
        return turns


def take_step(player, packet):
    from gga.protocol import validate

    obs, tools, _ = packet
    reply = player.step(obs, tools)
    assert not (getattr(reply, "meta", None) or {}).get("error")
    return [reply.tool, validate(reply.tool, reply.params, obs.info["width"], obs.info["height"])]


def replay(packets, count=None):
    from agent import Agent

    player = Agent()
    actions = []
    for packet in packets[:count]:
        action = take_step(player, packet)
        actions.append(action)
        if action != packet[2]:
            break
    return actions


def picture(jpeg):
    with Image.open(BytesIO(jpeg)) as data:
        return data.convert("RGB")


def exposure(packets):
    return [[sha256(jpeg).hexdigest() for _, jpeg in obs.frames[-4:]] for obs, _, _ in packets]


def measure_slots(packets):
    import agent
    import column_game

    title = packets[0][0]
    scene = packets[2][0]
    controls, goal = agent.game_instructions(title.info["controls"].lower(), title.info["description"].lower())
    assert column_game.column_rules(controls, goal)
    assert agent.key_prompt(title.image, "Enter")
    blank = agent.game_thumbnail(scene.image, 600)
    edges = column_game.board_grid(blank, agent.square_faces)
    faces = column_game.face_grid(blank, agent.square_faces)
    selected, _ = column_game.opening_grid(blank, agent.square_faces)
    assert faces and edges and len(faces[0]) == 7 and len(faces[1]) == 6
    prompts = agent.key_prompt(scene.image, "Space", positions=True)
    assert isinstance(prompts, frozenset)
    width, height = picture(scene.image).size
    boxes = sorted((round(l * width), round(t * height), round(r * width), round(b * height))
                   for l, t, r, b in prompts)
    return dict(images=exposure(packets), command=agent.entry_brief(controls, goal) is not None,
                repeats=sorted(column_game.automatic_matches(controls, goal)), space=len(boxes), space_boxes=boxes,
                edge=edges, faces=faces, selected=selected, thumbnail=blank.size,
                accepted=packets[1][0].last_action["run_frame"])


def measure_field(packets):
    from minefield import opening_grid

    first = picture(packets[0][0].image)
    ready = [picture(jpeg) for obs, _, _ in packets[2:4] for _, jpeg in obs.frames[-4:]]
    assert len(ready) == 8
    grids = [opening_grid(np.asarray(img.convert("L"), dtype=np.int16)) for img in [first, *ready]]
    grid = grids[0]
    assert grid and all(g == grid for g in grids)
    area = grid.xs[0], grid.ys[0], grid.xs[-1], grid.ys[-1]
    assert len({img.crop(area).tobytes() for img in ready}) == 1
    def pixels(image):
        return np.asarray(image, dtype=np.int16)
    base = pixels(ready[0])
    mask = np.zeros(base.shape[:2], dtype=bool)
    for img in ready[1:]:
        mask |= (pixels(img) != base).any(axis=2)
    y, x = np.nonzero(mask)
    bounds = (int(x.min()), int(y.min()), int(x.max()+1), int(y.max()+1))
    change = np.max(abs(pixels(first.crop(area)) - pixels(ready[0].crop(area))), axis=2)
    assert bounds[2] < area[0] and change.mean() > 25
    return dict(images=exposure(packets), board=area, moving=bounds, changed_pixels=int(mask.sum()),
                preview_changes=int((change > 35).sum()), board_frames=len(ready),
                board_hash=sha256(ready[0].crop(area).tobytes()).hexdigest(),
                accepted=packets[1][0].last_action["run_frame"])


def reports(args):
    sys.path[:0] = [str(args.modules), str(args.kit), str(args.benchmarks / "round-entry/tour")]
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py", "minefield.py")}
    columns = opening(args.benchmarks, "followup", "columns")
    started = opening(args.benchmarks, "followup", "columns", override="trial")
    field = opening(args.benchmarks, "crossed", "field")
    assert [packet[2] for packet in columns] == [WAIT] * 4
    assert [packet[2] for packet in started] == [ENTER, WAIT, WAIT, WAIT]
    assert [packet[2] for packet in field] == [ENTER, WAIT, WAIT, WAIT]
    assert exposure(columns)[0] == exposure(started)[0]
    assert all(columns[0][0].info[k] == started[0][0].info[k] for k in ("controls", "description"))
    slots, grid = measure_slots(started), measure_field(field)
    slots["actions"] = replay(columns)
    slots["after_key"] = replay(started)
    grid["actions"] = replay(field)
    grid["old_stall"] = [t[2] for t in field]
    if args.previous:
        assert not slots["command"] and not slots["repeats"] and slots["space"] > 0
        assert slots["actions"] == [WAIT] * 4 and slots["after_key"] == [WAIT]
        assert slots["selected"] == slots["edge"] != slots["faces"]
        assert grid["actions"] == grid["old_stall"]
    else:
        assert slots["command"] and slots["repeats"] and slots["space"] == 0
        assert slots["actions"] == [ENTER] and slots["after_key"][:2] == [ENTER, WAIT]
        assert slots["after_key"][2][0] == "click" and slots["selected"] == slots["faces"]
        assert grid["actions"][:3] == [ENTER, WAIT, WAIT] and grid["actions"][3][0] == "click"
    return dict(modules=pins, columns=slots, field=grid)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "benchmarks"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("--previous", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(reports(cli.parse_args()), indent=2))
