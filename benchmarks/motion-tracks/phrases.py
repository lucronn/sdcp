"""Measure first replies to paired instructions on four fixed camera packets."""
from argparse import ArgumentParser
from contextlib import chdir
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def targets(subject):
    yield f"Left-click the moving {subject}. Avoid red hazards.", f"Hit the {subject}."
    yield "Aim with the mouse. Left-click to fire.", f"Hit the moving {subject} eight times. Avoid red mines."
    yield f"Left click on the {subject} to score.", f"Track the moving {subject}. Red mines jam your shots."
    yield f"Click the moving {subject} once per hit.", f"Hit the {subject} for a point. Ignore red traps."
    yield f"Left-click the {subject}. A miss costs nothing.", f"Hit the moving {subject}. Never click a red mine."
    yield f"Left-click the moving {subject}.", f"Each hit on the {subject} lights a lamp. Red traps disable firing."


def courts(a, b, side, subject):
    keys = f"Arrow{a} or Arrow{b}"
    start = "Your first move starts play."
    action = f"Return the {subject}."
    yield f"Hold {keys} to move the {side} paddle. {start}", action
    yield f"Hold {a} or {b} to move the {side} paddle. {start}", f"Return the {subject} eight times."
    yield f"Use {keys} to slide the {side} paddle. {start}", f"Bounce the {subject} back for a point."
    yield f"Press {keys} to move the {side} bar. {start}", f"Keep the {subject} in play. Each return earns a point."
    yield f"Hold {keys} to steer the {side} paddle. Release to stop.", f"Catch the {subject}. Moving the paddle serves."
    yield f"Move the {side} paddle with {keys}. The first movement serves.", f"Return the {subject}. Misses reset the rally."


def variants(game):
    if game == "copper":
        return courts("Up", "Down", "left", "pearl")
    if game == "onyx":
        return courts("Left", "Right", "bottom", "gold orb")
    if game == "jade":
        return targets("green bullseye")
    assert game == "rose"
    return targets("gold flower")


def measure(folder, name, case, camera):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    row, context, packet, tools, _ = next(camera(folder, 149, partial(Client.serialize_request, None)))
    assert row["frame"] == packet["frame"] == 4 and len(packet["frames"]) == 4
    _, tool, proof = case["proof"][0]
    is_click = tool == "click"
    assert is_click == (name in {"jade", "rose"})
    stop = "Do not click until the countdown ends." if is_click else "Do not move until the countdown ends."
    axis = {"ArrowUp", "ArrowDown"} if name == "copper" else {"ArrowLeft", "ArrowRight"}

    def play(controls, goal):
        obs = Observation(**deepcopy(packet))
        obs.info.update(controls=controls, description=goal)
        choice = Agent().step(obs, [ToolSpec(**item) for item in tools])
        params = validate(choice.tool, choice.params, obs.info["width"], obs.info["height"])
        return dict(tool=choice.tool, params=params)

    def compatible(reply):
        params = reply["params"]
        if is_click:
            return reply["tool"] == "click" and hypot(params["x"] - proof["x"], params["y"] - proof["y"]) <= 12
        if reply["tool"] == "press_key":
            return params["key"] in axis
        return reply["tool"] == "hold_keys" and len(params["keys"]) == 1 and params["keys"][0] in axis

    trials = []
    for controls, goal in variants(name):
        normal = play(controls, goal)
        delayed = play(controls, goal + " " + stop)
        trials.append(dict(controls=controls, goal=goal, normal=normal, delayed=delayed,
                           compatible=compatible(normal), withheld=delayed["tool"] == "skip"))
    assert len(trials) == 6
    return dict(recorded_request=context["wire_sha256"], prohibition=stop, trials=trials,
                compatible=sum(t["compatible"] for t in trials), withheld=sum(t["withheld"] for t in trials))


def compare(args, stage):
    base = args.benchmarks / "motion-evidence"
    pin = digest(base / "transfer/registration.json")
    assert pin == "5dfbb72c7202f5f8d8003122dded43c687865222386e968a28ea940973f3f5ec"
    assert digest(base / "transfer/results.json") == "f75a0658dbfcf52a585be9a4e6e3c4b90079618cbb4324c96bc2c17483dd07b9"
    plan = read(base / "transfer/registration.json")
    grades = read(base / "transfer/results.json")
    assert grades["registration"] == pin
    helpers = run_path(str(args.benchmarks / "board-starts/replay.py"))
    for path, expected in helpers["READERS"].items():
        assert digest(args.benchmarks / path) == expected
    camera = run_path(str(args.benchmarks / helpers["CAMERA"]))["camera_turns"]
    receipts = run_path(str(args.benchmarks / "notebook-receipts/replay.py"))
    build = read(args.build)
    assert digest(args.book) == build["notebook"]
    files = receipts["restore"](args.book, args.benchmarks / helpers["CELLS"], stage)
    assert files == build["files"]
    sys.path[:0] = [str(stage), str(args.kit)]
    code = ["".join(c["source"]) for c in read(args.book)["cells"] if c["cell_type"] == "code"]
    assert len(run_path(str(args.benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])) == 8
    games = {}
    for name, case in plan["cases"].items():
        folder = args.archive / "pairs" / f"{name}-trial"
        card = grades["games"][name]["players"]["trial"]
        assert all(digest(folder / path) == expected for path, expected in card["evidence"].items())
        games[name] = measure(folder, name, case, camera)
    receipts["loaded_files"](stage, files, args.kit)
    return dict(registration=pin, notebook=digest(args.book), games=games,
                compatible=sum(v["compatible"] for v in games.values()),
                withheld=sum(v["withheld"] for v in games.values()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "book", "build", "archive", "output"):
        parser.add_argument(key, type=lambda value: Path(value).resolve())
    options = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as root, chdir(root):
        report = compare(options, Path.cwd())
    with options.output.open("x") as stream:
        print(json.dumps(report, indent=2), file=stream)
    print(report["compatible"], "of 24 openings and", report["withheld"], "of 24 waits")
