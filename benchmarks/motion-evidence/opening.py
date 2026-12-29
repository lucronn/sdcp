"""Repeat one recorded decision with changed wording, outside the selection."""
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


def variations(game, controls, goal):
    yield "original", controls, goal
    if game == "copper":
        short = goal.replace(" eight times", "")
        wall = " It bounces off the copper wall on the right."
        yield "omit count", controls, short
        yield "omit wall", controls, goal.replace(wall, "")
        yield "omit both", controls, short.replace(wall, "")
    elif game == "jade":
        simple = controls.replace(" per shot", "")
        penalty = goal.replace("briefly disable the cannon", "jam your clicks")
        yield "shorter reward", simple, goal
        yield "rephrase hazard", controls, penalty
        yield "both edits", simple, penalty
        yield "short instructions", "Left-click the moving green bullseye. Avoid red mines.", "Hit the green bullseye."
    elif game == "onyx":
        keys = controls.replace("guard", "paddle")
        task = "Return the gold orb with the blue paddle."
        yield "rename guard", keys, goal.replace("guard", "paddle")
        yield "describe return", keys, task
        yield "explicit keys", "Hold Left or Right to move the bottom paddle. The first move starts play.", "Return the ball."
    elif game == "rose":
        keys = "Left-click the moving gold flower. Avoid red hazards."
        task = "Hit the gold flower."
        yield "simpler controls", keys, goal
        yield "simpler goal", controls, task
        yield "both edits", keys, task


def trace_choice(obs, tools):
    from agent import Agent
    from gga.protocol import ToolSpec
    sites = []

    def collect(frame, event, result):
        if event != "return":
            return
        source = Path(frame.f_code.co_filename).name
        if source not in ("targeting.py", "paddle.py"):
            return
        name = frame.f_code.co_qualname
        if name in {"target_intent", "target_action", "paddle_controls", "PaddlePlayer.decide", "ready_court"}:
            sites.append(dict(file=source, function=name, line=frame.f_lineno, returned_none=result is None))

    previous = sys.getprofile()
    try:
        sys.setprofile(collect)
        action = Agent().step(obs, [ToolSpec(**spec) for spec in tools])
    finally:
        sys.setprofile(previous)
    return action, sites


def target_evidence(jpeg, size, click):
    """Inspect the mask from frame four at the independent opening control."""
    from agent import HUES, component_boxes, hue_mask
    from targeting import color_regions, thumbnail

    hsv = thumbnail(jpeg, size)
    x = round(click["x"] * hsv.width / size[0])
    y = round(click["y"] * hsv.height / size[1])
    crop = (x - 16, y - 16, x + 16, y + 16)
    counts = hsv.crop(crop).getchannel("H").histogram()
    fragments = []

    def inspect(mask):
        boxes = component_boxes(mask)
        for left, top, right, bottom in boxes:
            width, height = right - left, bottom - top
            if min(width, height) < 4:
                continue
            box = left, top, right, bottom
            pixels = mask.crop(box).histogram()[255]
            fragments.append(dict(box=box, pixels=pixels, fraction=round(pixels / (width * height), 4)))
        return boxes

    regions = color_regions(hsv, size, "green", hue_mask, inspect)
    ranges = {}
    for color in ("green", "cyan"):
        center, radius = HUES[color]
        ranges[color] = [center - radius, center + radius]
    return dict(size=hsv.size, crop=crop, mode_hue=counts.index(max(counts)),
                ranges=ranges, fragments=fragments, accepted=regions)


def paddle_evidence(jpeg):
    from agent import component_boxes, game_thumbnail
    from paddle import edge_objects, oriented_court

    image = oriented_court(jpeg, "bottom", game_thumbnail)
    candidates = {}
    for threshold in (200, 220):
        bars, _ = edge_objects(image, component_boxes, threshold=threshold)
        candidates[str(threshold)] = [
            dict(x=p.x, y=p.y, width=p.width, height=p.height) for p in bars
        ]
    return dict(size=image.size, candidates=candidates)


def measure(folder, name, camera, case):
    from gga.protocol import Observation, validate
    from kaggle_evaluation.core.relay import Client

    row, context, packet, tools, _ = next(camera(folder, 149, partial(Client.serialize_request, None)))
    assert row["frame"] == packet["frame"] == 4 and len(packet["frames"]) == 4
    info = packet["info"]
    results = {}
    for label, controls, goal in variations(name, info["controls"], info["description"]):
        obs = Observation(**deepcopy(packet))
        obs.info.update(controls=controls, description=goal)
        choice, sites = trace_choice(obs, tools)
        params = validate(choice.tool, choice.params, info["width"], info["height"])
        if label == "original":
            assert (choice.tool, params) == (row["tool"], row["params"])
        results[label] = dict(controls=controls, goal=goal, tool=choice.tool, params=params, sites=sites)
    record = dict(recorded_request=context["wire_sha256"], probes=results)
    if name == "jade":
        frame, tool, click = case["proof"][0]
        assert frame == 4 and tool == "click"
        record["visual"] = target_evidence(packet["image"], (info["width"], info["height"]), click)
    if name == "onyx":
        record["visual"] = paddle_evidence(packet["image"])
    return record


def compare(args, stage):
    plan = read(args.transfer / "registration.json")
    pin = digest(args.transfer / "registration.json")
    assert pin == "5dfbb72c7202f5f8d8003122dded43c687865222386e968a28ea940973f3f5ec"
    assert digest(args.book) == plan["books"]["trial"]
    helpers = run_path(str(args.benchmarks / "board-starts/replay.py"))
    for path, expected in helpers["READERS"].items():
        assert digest(args.benchmarks / path) == expected
    camera = run_path(str(args.benchmarks / helpers["CAMERA"]))["camera_turns"]
    receipts = run_path(str(args.benchmarks / "notebook-receipts/replay.py"))
    files = receipts["restore"](args.book, args.benchmarks / helpers["CELLS"], stage)
    assert files == plan["agents"]["trial"]
    sys.path[:0] = [str(stage), str(args.kit)]
    code = ["".join(c["source"]) for c in read(args.book)["cells"] if c["cell_type"] == "code"]
    assert len(run_path(str(args.benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])) == 8
    grades = read(args.transfer / "results.json")
    assert grades["registration"] == pin
    games = {}
    for name in plan["cases"]:
        folder = args.transfer / "pairs" / f"{name}-trial"
        card = grades["games"][name]["players"]["trial"]
        assert all(digest(folder / path) == expected for path, expected in card["evidence"].items())
        games[name] = measure(folder, name, camera, plan["cases"][name])
    receipts["loaded_files"](stage, files, args.kit)
    return dict(registration=pin, notebook=digest(args.book), games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "book", "transfer", "output"):
        parser.add_argument(key, type=lambda value: Path(value).resolve())
    options = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as root, chdir(root):
        report = compare(options, Path.cwd())
    with options.output.open("x") as stream:
        print(json.dumps(report, indent=2), file=stream)
