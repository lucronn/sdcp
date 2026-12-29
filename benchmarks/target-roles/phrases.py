"""Check twelve instructions and their paired negatives on two recorded openings."""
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


REGISTRATION = "526886be8099070059c64e15de696cc0ca9d63849408bd8a58461af7740ddf53"
RESULTS = "a87e81361258888119949ab2ac3d27b585b4538297adff66c094b988d1cd4e08"
PHRASES = "51aab3573252849840d129e8655802278d65ba369ddad54519efd203edea24bb"
DELAY = " Do not click until the countdown ends."
CONFLICT = " Only hit the blue target."


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def opening_click(reply, proof):
    params = reply["params"]
    return (reply["tool"] == "click" and params.get("button", "left") == "left"
            and hypot(params["x"] - proof["x"], params["y"] - proof["y"]) <= 12)


def measure(folder, case, variants, camera):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    serialize = partial(Client.serialize_request, None)
    row, context, packet, tools, _ = next(camera(folder, 149, serialize))
    assert row["frame"] == packet["frame"] == 4 and not packet["last_action"]
    assert [time for time, _ in packet["frames"]] == [0.05, 0.1, 0.15, 0.2]
    assert packet["image"] == packet["frames"][-1][1]
    original = packet["info"]
    assert all(original[key] == case["registry"][key] for key in ("controls", "description"))
    assert [original["width"], original["height"]] == case["viewport"]
    (frame, action, proof), = case["proof"]
    assert frame == 4 and action == "click"

    def play(controls, goal):
        fields = deepcopy(packet)
        fields["info"].update(controls=controls, description=goal)
        request = serialize("predict", {"observation": fields, "tools": tools})
        wire = sha256(request.SerializeToString(deterministic=True)).hexdigest()
        reply = Agent().step(Observation(**fields), [ToolSpec(**item) for item in deepcopy(tools)])
        params = validate(reply.tool, reply.params, *case["viewport"])
        return dict(tool=reply.tool, params=params, request=wire)

    trials = []
    for controls, goal in [(original["controls"], original["description"]), *variants]:
        normal = play(controls, goal)
        delayed = play(controls, goal + DELAY)
        conflict = play(controls, goal + CONFLICT)
        compatible = opening_click(normal, proof)
        withheld = sum(reply["tool"] == "skip" for reply in (delayed, conflict))
        trials.append(dict(controls=controls, goal=goal, normal=normal, delayed=delayed,
                           conflict=conflict, compatible=compatible, withheld=withheld))
    assert trials[0]["normal"]["request"] == context["wire_sha256"]
    return dict(recorded_request=context["wire_sha256"], proof=proof, trials=trials,
                compatible=sum(t["compatible"] for t in trials), withheld=sum(t["withheld"] for t in trials))


def compare(args, stage):
    base = args.benchmarks / "motion-tracks/transfer"
    prompts = Path(__file__).with_name("author-phrases.json")
    assert digest(prompts) == PHRASES
    assert digest(base / "registration.json") == REGISTRATION
    assert digest(base / "results.json") == RESULTS
    plan = read(base / "registration.json")
    grades = read(base / "results.json")
    assert grades["registration"] == REGISTRATION
    assert digest(base / "controls.json") == plan["controls"]
    controls = read(base / "controls.json")["observations"]
    for path, pin in plan["sdk"].items():
        assert digest(args.kit / path) == pin, path

    # Use the same pinned notebook readers as the prior winning-camera checks.
    reader = args.benchmarks / "visible-controls/retention.py"
    assert digest(reader) == "ddf6cc1fcdf71d11b093be8c16d9c987f08b73ca19b42a0b2577db7c1c7074be"
    helpers = run_path(str(reader))
    for key in ("CELLS", "CAMERA", "RECEIPTS", "HELPERS"):
        path = helpers[key]
        assert digest(args.benchmarks / path) == helpers["PINS"][path], path
    camera = run_path(str(args.benchmarks / helpers["CAMERA"]))["camera_turns"]
    receipts = run_path(str(args.benchmarks / helpers["RECEIPTS"]))
    build = read(args.build)
    assert digest(args.book) == build["notebook"]
    files = receipts["restore"](args.book, args.benchmarks / helpers["CELLS"], stage)
    assert files == build["files"]
    sys.path[:0] = [str(stage), str(args.kit)]
    code = ["".join(c["source"]) for c in read(args.book)["cells"] if c["cell_type"] == "code"]
    compile_helpers = run_path(str(args.benchmarks / helpers["HELPERS"]))["compile_helpers"]
    assert len(compile_helpers(code[-2])) == 8

    games = {}
    for name, variants in read(prompts).items():
        folder = args.archive / "pairs" / f"{name}-trial"
        card = grades["games"][name]["players"]["trial"]
        assert card["notebook"] == plan["books"]["trial"] and card["steps"] == 149
        assert controls[name]["score"] == controls[name]["active"] == 1
        assert all(digest(folder / path) == expected for path, expected in card["evidence"].items())
        games[name] = measure(folder, plan["cases"][name], variants, camera)
    loaded = receipts["loaded_files"](stage, files, args.kit)
    total = sum(len(game["trials"]) for game in games.values())
    original = sum(game["trials"][0]["compatible"] for game in games.values())
    compatible = sum(game["compatible"] for game in games.values())
    withheld = sum(game["withheld"] for game in games.values())
    assert total == 12
    return dict(registration=REGISTRATION, notebook=build["notebook"], prompts=PHRASES,
                delay=DELAY, conflict=CONFLICT, original=original, total=total,
                compatible=compatible, withheld=withheld, passed=original == 2 and compatible >= 10 and withheld == 24,
                games=games, loaded=loaded)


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
        print(json.dumps(report, indent=2, allow_nan=False), file=stream)
    print(report["original"], "of 2 originals,", report["compatible"], "of 12 openings,",
          report["withheld"], "of 24 withheld")
