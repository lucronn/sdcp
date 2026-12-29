"""Check four ways to name a moving target on the same two recorded openings."""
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


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def compare(folder, color, camera, labels):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    turns = camera(folder, 149, partial(Client.serialize_request, None))
    row, context, packet, tools, _ = next(turns)
    assert packet["frame"] == row["frame"] == 4 and row["tool"] == "click"
    assert len(packet["frames"]) == 4 and packet["image"] == packet["frames"][-1][1]
    reference = dict(tool=row["tool"], params=row["params"])

    def play(controls, goal, mode="moving"):
        obs = Observation(**deepcopy(packet))
        obs.info.update(controls=controls, description=goal)
        if mode == "stationary":
            obs.frames = [(t, obs.image) for t, _ in obs.frames]
        if mode == "incomplete":
            obs.frames = obs.frames[1:]
        choice = Agent().step(obs, [ToolSpec(**item) for item in tools])
        params = validate(choice.tool, choice.params, obs.info["width"], obs.info["height"])
        return dict(tool=choice.tool, params=params)

    trials = {}
    for index, name in enumerate(labels):
        subject = f"the moving {color} {name}"
        basic = f"Left-click {subject}. Avoid red mines."
        plain = f"Hit the {color} {name}."
        goals = f"Light all eight lamps by hitting {subject}."
        intent = f"Left-click {subject} to score a hit. Avoid the red X mines."
        track = f"Track {subject} among the red X mines."
        trials[name] = dict(
            plain=play(basic, plain),
            scoring=play(basic, goals),
            purpose=play(intent, plain),
            tracking=play(intent, track),
            conflict=play(intent, track.replace(name, labels[index - 1])),
            conditional=play(intent, track[:-1] + " only when it flashes."),
            hazardous=play(basic, goals + f" Never click the {color} {name}."),
            bad_color=play(intent, goals.replace(color, "red")),
            stationary=play(intent, track, "stationary"),
            incomplete=play(intent, track, "incomplete"),
        )
    totals = {}
    for key in next(iter(trials.values())):
        expected = reference if key in ("plain", "scoring", "purpose", "tracking") else dict(tool="skip", params={})
        totals[key] = sum(item[key] == expected for item in trials.values())
    return dict(original_request=context["wire_sha256"], color=color, reference=reference,
                matches=totals, trials=trials)


def evaluate(args, work):
    previous = args.benchmarks / "motion-binding"
    assert digest(previous / "labels.py") == "93299e3980d79336e8c863fe1c7ef3d6d8f4aafeaa94e1129265e2bb805955d5"
    assert digest(previous / "prepare.py") == "590f97236422cf66efc9ec5da2119529908c6b7c90d8e6c96d6f06099c87e1b4"
    old = run_path(str(previous / "labels.py"))
    source = previous / "rematch"
    assert digest(source / "registration.json") == old["REGISTRATION"]
    assert digest(source / "results.json") == "f775d4acadd37738a97fde148a5a51bc5f16f87c1547ba5c3a59c9af77a92570"
    plan = read(source / "registration.json")
    lab = work / "rematch"
    run_path(str(previous / "prepare.py"))["prepare"]("rematch", args.benchmarks, previous / "build.json", lab)
    run_path(str(lab / "archive.py"))["unpack"](source / "cameras", lab)
    cards = read(source / "results.json")["games"]
    labels = list(old["names"]())
    stage = Path.cwd()
    helpers = run_path(str(args.benchmarks / "board-starts/replay.py"))
    for path, pin in helpers["READERS"].items():
        assert digest(args.benchmarks / path) == pin
    camera = run_path(str(args.benchmarks / helpers["CAMERA"]))["camera_turns"]
    receipts = run_path(str(args.benchmarks / "notebook-receipts/replay.py"))
    build = read(args.build)
    assert digest(args.book) == build["notebook"]
    modules = receipts["restore"](args.book, args.benchmarks / helpers["CELLS"], stage)
    assert modules == build["files"]
    sys.path[:0] = [str(stage), str(args.kit)]
    code = ["".join(c["source"]) for c in read(args.book)["cells"] if c["cell_type"] == "code"]
    assert len(run_path(str(args.benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])) == 8
    assert len(set(labels)) == 12
    for file in modules:
        body = (stage / file).read_text().casefold()
        assert all(word not in body for word in labels)
    games = {}
    for game, color in (("range", "mint"), ("flight", "green")):
        folder = lab / "pairs" / f"{game}-trial"
        card = cards[game]["players"]["trial"]
        assert card["notebook"] == plan["books"]["trial"]
        assert all(digest(folder / file) == pin for file, pin in card["evidence"].items())
        games[game] = compare(folder, color, camera, labels)
    receipts["loaded_files"](stage, modules, args.kit)
    totals = {key: sum(v["matches"][key] for v in games.values()) for key in games["range"]["matches"]}
    return dict(registration=old["REGISTRATION"], notebook=build["notebook"], matches=totals, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "book", "build", "out"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as work, TemporaryDirectory() as stage, chdir(stage):
        result = evaluate(args, Path(work))
    with args.out.open("x") as output:
        print(json.dumps(result, indent=2), file=output)
    print(result["matches"])
