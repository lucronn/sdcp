"""Compare target names using the same two recorded opening observations."""
from argparse import ArgumentParser
from contextlib import chdir
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


FREEZE = "https://github.com/lucronn/sdcp/issues/391#issuecomment-8175111413"
REGISTRATION = "54127666e5c6510ee8d3ec9263eaff56d64c030e4e36930506d4acacc1f56c0f"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def names():
    # Six consonant/vowel pairs keep each word singular and within the reader's length limit.
    consonants, vowels = "bcdfghjklmnpqrtvwxz", "aeiou"
    for index in range(12):
        seed = sha256(f"{FREEZE}/{index}".encode()).digest()
        yield "".join(consonants[b % len(consonants)] + vowels[b // len(consonants) % 5] for b in seed[:6])


def compare(folder, color, camera, labels):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    turns = camera(folder, 149, partial(Client.serialize_request, None))
    first, context, packet, tools, _ = next(turns)
    assert packet["frame"] == first["frame"] == 4 and first["tool"] == "click"
    assert len(packet["frames"]) == 4 and packet["image"] == packet["frames"][-1][1]

    def act(label, goal, condition="normal"):
        obs = Observation(**deepcopy(packet))
        obs.info["controls"] = f"Left-click the moving {color} {label}. Avoid red mines."
        obs.info["description"] = f"Hit eight {color} {goal}s."
        if condition == "stationary":
            obs.frames = [(t, obs.image) for t, _ in obs.frames]
        if condition == "incomplete":
            obs.frames = obs.frames[1:]
        reply = Agent().step(obs, [ToolSpec(**spec) for spec in tools])
        params = validate(reply.tool, reply.params, obs.info["width"], obs.info["height"])
        return dict(tool=reply.tool, params=params)

    reference = act("target", "target")
    trials = {}
    for index, label in enumerate(labels):
        trials[label] = dict(matched=act(label, label), conflict=act(label, labels[index - 1]),
                             stationary=act(label, label, "stationary"), incomplete=act(label, label, "incomplete"))
    matches = sum(row["matched"] == reference and reference["tool"] == "click" for row in trials.values())
    stops = sum(row[key]["tool"] == "skip" for row in trials.values()
                for key in ("conflict", "stationary", "incomplete"))
    return dict(input=context["wire_sha256"], color=color, generic=reference,
                original_click=first["params"], same_click=matches, withheld=stops, results=trials)


def evaluate(args):
    source = args.rematch / "registration.json"
    assert digest(source) == REGISTRATION
    plan = read(source)
    role, = [key for key, pin in plan["books"].items() if pin == digest(args.book)]
    stage = Path.cwd()
    sys.path[:0] = [str(stage), str(args.kit)]
    board = run_path(str(args.benchmarks / "board-starts/replay.py"))
    receipts = run_path(str(args.benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](args.book, args.benchmarks / board["CELLS"], stage)
    assert modules == plan["agents"][role]
    code = ["".join(c["source"]) for c in read(args.book)["cells"] if c["cell_type"] == "code"]
    assert len(run_path(str(args.benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])) == 8
    labels = list(names())
    assert len(set(labels)) == 12 and all(word not in "".join(code).lower() for word in labels)
    reader = args.benchmarks / board["CAMERA"]
    assert digest(reader) == plan["readers"][board["CAMERA"]]
    camera = run_path(str(reader))["camera_turns"]
    games = {}
    for game, color in (("range", "mint"), ("flight", "green")):
        folder = args.rematch / "pairs" / f"{game}-trial"
        recorded = read(args.rematch / "results.json")["games"][game]["players"]["trial"]
        assert all(digest(folder / name) == sig for name, sig in recorded["evidence"].items())
        games[game] = compare(folder, color, camera, labels)
    receipts["loaded_files"](stage, modules, args.kit)
    return dict(freeze=FREEZE, registration=REGISTRATION, notebook=digest(args.book), games=games,
                matches=sum(g["same_click"] for g in games.values()),
                withheld=sum(g["withheld"] for g in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("rematch", "benchmarks", "kit", "book", "out"):
        cli.add_argument(name, type=lambda x: Path(x).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        result = evaluate(args)
    with args.out.open("x") as stream:
        print(json.dumps(result, indent=2), file=stream)
    print(result["matches"], "of 24 identical clicks,", result["withheld"], "of 72 controls withheld")
