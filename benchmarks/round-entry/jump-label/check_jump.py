"""Test the first six requests of a real runner and altered captions made from its pixels."""
from argparse import ArgumentParser
from copy import deepcopy
from functools import partial
from hashlib import sha256
from io import BytesIO
from itertools import islice
import json
from pathlib import Path
from random import Random
from runpy import run_path
import sys

from PIL import Image


REGISTERED = "f7de12dee257dc38429542b5e1a95dacb9fa914a04a3753ffb2522f299d526dd"


def load(benchmarks, folder):
    from gga.protocol import Observation, ToolSpec
    from kaggle_evaluation.core.relay import Client

    archive = benchmarks / "round-entry/meaning/rematch"
    assert sha256((archive / "registration.json").read_bytes()).hexdigest() == REGISTERED
    report = json.loads((archive / "results.json").read_bytes())
    assert report["registration"] == REGISTERED
    original = report["games"]["runner"]["players"]["trial"]
    for name, pin in original["evidence"].items():
        assert sha256((folder / name).read_bytes()).hexdigest() == pin
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    stream = camera(folder, 149, partial(Client.serialize_request, None))
    observations = []
    for row, _, packet, tools, _ in islice(stream, 6):
        assert row["frame"] == 4 * (len(observations) + 1)
        observations.append((Observation(**packet), [ToolSpec(**t) for t in tools]))
    assert len(observations) == 6
    return observations


def run_player(stream):
    from agent import Agent
    from gga.protocol import validate

    player = Agent()
    replies = []
    released = None
    for obs, tools in stream:
        action = player.step(obs, tools)
        params = validate(action.tool, action.params, 640, 400)
        replies.append([action.tool, params])
        if released is None and player.unfamiliar.entry is None:
            released = obs.frame
    return dict(released=released, replies=replies)


def check_jump(result):
    replies = result["replies"]
    if len(replies) != 6 or result["released"] != 12:
        return False
    if [tool for tool, _ in replies] != ["press_key", "skip", "skip", "skip", "skip", "sequence"]:
        return False
    steps = replies[-1][1]["steps"]
    return replies[0][1] == {"key": "Space"} and any(step["keys"] == ["Space"] for step in steps)


def footer(jpeg):
    with Image.open(BytesIO(jpeg)) as im:
        return im.crop((0, 340, 640, 400))


def render(data, band, shift, quality):
    with Image.open(BytesIO(data)) as image:
        background = Image.new("RGB", band.size, band.getpixel((0, 10)))
        background.paste(band, tuple(shift))
        image.paste(background, (0, 340))
        out = BytesIO()
        image.save(out, "JPEG", quality=quality)
        return out.getvalue()


def label(source, mode):
    menu = footer(source[0][0].image)
    current = footer(source[2][0].image)
    if mode == "menu":
        return menu
    blank = current.getpixel((0, 10))
    if mode == "launch":
        menu.paste(blank, (298, 0, 640, 60))
        return menu
    if mode == "missing":
        current.paste(blank, (270, 0, 640, 60))
    if mode == "wrong":
        current.paste(blank, (270, 0, 640, 60))
        current.paste(menu.crop((265, 0, 294, 60)), (273, 0))
    if mode == "prefix":
        current.paste(menu.crop((119, 0, 178, 60)), (127, 0))
    if mode == "suffix":
        current.paste(menu.crop((119, 0, 178, 60)), (322, 0))
    return current


def scenario(source, mode, launch_shift=(0, 0), live_shift=(0, 0), quality=92):
    rows = deepcopy(source)
    if mode == "refused":
        rows[1][0].last_action["ok"] = False
    elif mode == "no_receipt":
        rows[1][0].last_action.clear()
    for observation, _ in rows:
        if observation.frame < 12:
            continue
        if mode == "held":
            observation.held["keys"] = ["Space"]
        elif mode == "pending":
            observation.program_left_s = .05
        elif mode == "still":
            observation.frames = [(t, observation.image) for t, _ in observation.frames]
        elif mode == "incomplete":
            observation.frames = observation.frames[1:]
    if mode in ("refused", "no_receipt", "held", "pending", "still", "incomplete"):
        return rows
    initial = label(source, "menu")
    active = label(source, mode)
    for obs, _ in rows:
        frames = []
        for i, (stamp, jpeg) in enumerate(obs.frames):
            before = obs.frame < 12 or (mode == "transient" and i == 0)
            band, shift = (initial, launch_shift) if before else (active, live_shift)
            frames.append((stamp, render(jpeg, band, shift, quality)))
        obs.frames, obs.image = frames, frames[-1][1]
    return rows


def controls(source):
    baseline = run_player(source)
    assert check_jump(baseline), baseline
    failures = {}
    modes = ("refused", "no_receipt", "held", "pending", "still", "incomplete",
             "menu", "launch", "wrong", "prefix", "suffix", "missing", "transient")
    for mode in modes:
        result = run_player(scenario(source, mode))
        if (result["released"] is not None or result["replies"][0] != baseline["replies"][0]
                or any(a != ["skip", {}] for a in result["replies"][1:])):
            failures[mode] = result
    assert not failures, failures
    from agent import Agent
    reused = Agent()
    for obs, tools in scenario(source, "refused"):
        reused.step(obs, tools)
    actions = [reused.step(obs, tools) for obs, tools in source]
    assert [[a.tool, a.params] for a in actions] == baseline["replies"]
    return dict(original=baseline, held_back=modes, reset=True)


def variants(source, seed):
    rng = Random(seed)
    rows = []
    for i in range(24):
        launch = [rng.randint(-74, 74), rng.randint(-5, 5)]
        moving = [rng.randint(-105, 105), rng.randint(-5, 5)]
        quality = (55, 67, 79, 91)[i % 4]
        scenarios = ("play", "menu", "wrong", "prefix", "transient")
        results = {}
        for mode in scenarios:
            trial = run_player(scenario(source, mode, launch, moving, quality))
            results[mode] = dict(started=trial["replies"][0] == ["press_key", {"key": "Space"}],
                                 released=trial["released"], jump=check_jump(trial),
                                 active=sum(tool != "skip" for tool, _ in trial["replies"][1:]))
        rows.append(dict(launch=launch, moving=moving, quality=quality, outcomes=results))
    counts = {}
    for mode in rows[0]["outcomes"]:
        entries = [row["outcomes"][mode] for row in rows]
        counts[mode] = {key: sum(bool(e[key]) for e in entries)
                        for key in ("started", "released", "jump", "active")}
    return dict(seed=seed, counts=counts, cases=rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("modules", "kit", "benchmarks", "camera"):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    observed = load(args.benchmarks, args.camera)
    result = controls(observed) if args.seed is None else variants(observed, args.seed)
    pin = sha256((args.modules / "agent.py").read_bytes()).hexdigest()
    print(json.dumps(dict(agent=pin, **result), indent=2))
