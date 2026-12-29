from pathlib import Path
from hashlib import sha256
from io import BytesIO, StringIO
import json
import sys
import unittest
from argparse import ArgumentParser

from PIL import Image, ImageDraw


def snapshot(observation, extra):
    frames = []
    for tick in range(1, 5):
        image = Image.new("RGB", (320, 180), "#202835")
        draw = ImageDraw.Draw(image)
        for x, y, radius, color in [(40 + 9*tick, 54, 13, "red"), (143 - 4*tick, 54, 11, "lime")]:
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)
        if extra:
            x = 246 - 4*tick
            draw.ellipse((x-9, 121, x+9, 139), fill="red")
        buffer = BytesIO()
        image.save(buffer, "JPEG", quality=92)
        frames.append((tick / 20, buffer.getvalue()))
    observation.info["description"] += " Avoid green targets."
    observation.frames = frames
    observation.image = frames[-1][1]


def measure(build, kit, bench):
    from runpy import run_path
    book = (build / "sdcp-contest.ipynb").read_bytes()
    loader = bench / "submission-output/compact-policy-sources/notebook_imports.py"
    files = dict(run_path(str(loader))["python_cells"](json.loads(book)))
    assert all((build / "modules" / name).read_bytes() == data for name, data in files.items())
    sys.path[:0] = [str(build / "modules"), str(kit)]
    sys.path.extend(str(bench / name) for name in ("pointer-openings", "directed-drags",
                                                  "unfamiliar-game-coverage", "target-exclusions"))
    import agent
    from gga.protocol import tools, validate
    import test_targeting
    import test_opening

    assert Path(agent.__file__).resolve() == build / "modules/agent.py"
    moves = {}
    for extra in (False, True):
        obs = test_targeting.request()
        snapshot(obs, extra)
        action = agent.Agent().step(obs, tools(320, 180))
        validate(action.tool, action.params, 320, 180)
        moves["alternative" if extra else "blocked"] = dict(tool=action.tool, params=action.params,
            images=[sha256(jpeg).hexdigest() for _, jpeg in obs.frames])
    history = {}
    for start, label in (("Click Start only if ready.", "triangle"), ("Click START to begin.", "word")):
        player = agent.Agent()
        obs = test_opening.packet(4, start, title=label)
        act = player.step(obs, tools(320, 180))
        history[start] = dict(tool=act.tool, params=act.params)
    failures = []
    for name in ("test_opening", "test_targeting", "test_drag", "test_exclusions"):
        suite = unittest.defaultTestLoader.loadTestsFromName(name)
        result = unittest.TextTestRunner(stream=StringIO()).run(suite)
        assert not result.errors and not result.skipped and result.testsRun
        failures.extend(test.id() for test, _ in result.failures)
        print(name, result.testsRun, len(result.failures))
    return dict(notebook=sha256(book).hexdigest(), moves=moves, openings=history, failures=failures)


if __name__ == "__main__":
    parser = ArgumentParser(description="Verify labeled starts and two camera decisions")
    for name in ("build", "kit", "benchmarks", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = measure(args.build.resolve(), args.kit.resolve(), args.benchmarks.resolve())
    with args.output.open("x") as file:
        print(json.dumps(report, indent=2), file=file)
    print({key: value["tool"] for key, value in report["moves"].items()}, report["openings"])
    if report["failures"]:
        print(report["failures"])
        raise SystemExit(1)
    action = report["moves"]["alternative"]
    assert report["moves"]["blocked"]["tool"] == "skip" and action["tool"] == "click"
    assert abs(action["params"]["x"]-214) < 4 and abs(action["params"]["y"]-130) < 4
