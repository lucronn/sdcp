"""Replay the first four pictures with each development rewrite of the instructions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def replay(modules, kit, archive):
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    camera = run_path(str(HERE / "test_serve.py"), init_globals={"Observation": Observation})["camera"]
    build = read(modules.parent / "build.json")
    for name, pin in build["files"].items():
        assert sha256((modules / name).read_bytes()).hexdigest() == pin
    records = {}
    for game, variants in read(HERE / "wordings.json").items():
        folder = archive / "fresh/pairs" / (game + "-trial")
        opening = next(camera(folder))
        assert opening.frame == 4 and not opening.last_action
        opening.info = opening.info.copy()
        replies = []
        for description, controls in variants:
            opening.info.update(description=description, controls=controls)
            size = opening.info["width"], opening.info["height"]
            action = Agent().step(opening, tools(*size))
            assert validate(action.tool, action.params, *size) == action.params
            replies.append(dict(tool=action.tool, params=action.params))
        records[game] = dict(image=sha256(opening.image).hexdigest(), replies=replies)
    return dict(notebook=build["notebook"], games=records)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "archive", "output"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated:
        cli.error("Use python -I -B with assertions enabled")
    report = replay(args.modules, args.kit, args.archive)
    with args.output.open("x") as stream:
        print(json.dumps(report, indent=2), file=stream)
    for key, game in report["games"].items():
        print(key, [r["tool"] for r in game["replies"]])
