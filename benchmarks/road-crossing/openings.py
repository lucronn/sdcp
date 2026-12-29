"""Locate the first divergent action when clarifying the original road descriptions."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def examine(lab, benchmarks, modules, kit):
    plan = read(lab / "registration.json")
    report = read(lab / "results.json")
    assert report["registration"] == digest(lab / "registration.json")
    for name, pin in plan["agents"]["trial"].items():
        assert digest(modules / name) == pin
    helpers = run_path(str(benchmarks / "board-starts/replay.py"))
    reader = helpers["CAMERA"]
    assert digest(benchmarks / reader) == helpers["READERS"][reader]
    camera = run_path(str(benchmarks / reader))["camera_turns"]
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client
    from moving_lanes import road_instructions

    # Written after seeing the games. Explicitly name the pictured traffic.
    alternatives = {
        "birch": {"description": "Guide the pink hiker through traffic from the bottom to the top curb."},
        "dune": {"controls": "Tap an arrow key to hop one lane. Wait for gaps between trucks."},
        "kite": {"controls": "Tap WASD to hop one space.",
                 "description": "Guide the pink crab from the top through traffic to the bottom."},
        "rush": {"description": "Walk the lime robot through traffic from the bottom dock to the top."},
    }
    result = {}
    for name, case in plan["cases"].items():
        card = report["games"][name]["players"]["trial"]
        folder = lab / "pairs" / (name + "-trial")
        for file, pin in card["evidence"].items():
            assert digest(folder / file) == pin
        player = Agent()
        registry = case["registry"]
        fields = alternatives[name]
        original = road_instructions(registry["controls"], registry["description"])
        revised = {**registry, **fields}
        binding = road_instructions(revised["controls"], revised["description"])
        probe = dict(original=original, edited=fields, binding=binding, first_difference=None)
        for row, _, packet, specs, _ in camera(folder, 149, partial(Client.serialize_request, None)):
            observation = Observation(**packet)
            assert all(observation.info[k] == registry[k] for k in ("description", "controls"))
            observation.info.update(fields)
            action = player.step(observation, [ToolSpec(**spec) for spec in specs])
            args = validate(action.tool, action.params, observation.info["width"], observation.info["height"])
            probe["checked"] = observation.frame // 4
            if (action.tool, args) != (row["tool"], row["params"]):
                probe["first_difference"] = dict(frame=observation.frame, original=row["tool"],
                                                proposed=action.tool, params=args)
                break
        result[name] = probe
    return dict(registration=report["registration"], notebook=plan["books"]["trial"], probes=result)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "modules", "kit"):
        cli.add_argument(arg, type=lambda x: Path(x).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(examine(**vars(cli.parse_args())), indent=2))
