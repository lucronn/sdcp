"""Replay the candidate and identify every decision changed by the extra overlap allowance."""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / "steering-timeline"))
from observe import inspect


def stock_reader(path):
    spec = spec_from_file_location("comparison_stock_racer", path / "agent.py")
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.separate_descending_car


def trace(race, role, stock):
    import agent
    import json

    candidate = agent.separate_descending_car
    decisions = []
    keys = ([], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"])

    def compare(directions, marks, fringe, car, obs, speed):
        ordinary = stock(directions, marks, fringe, car, obs, speed)
        changed = candidate(directions, marks, fringe, car, obs, speed)
        if tuple(ordinary) != tuple(changed):
            x, y = car[:2]
            for tick in range(obs.frame, obs.frame + len(directions)):
                x, y = agent.track_position_at_tick(x, y, obs.program, tick)
            decisions.append(
                dict(
                    frame=obs.frame,
                    image=sha256(obs.image).hexdigest(),
                    car=list(car),
                    queued_center=[x, y],
                    scroll=speed,
                    orange=[list(box) for box in marks],
                    ordinary_keys=[keys[k] for k in ordinary],
                    changed_keys=[keys[k] for k in changed],
                )
            )
        return changed

    with patch.object(agent, "separate_descending_car", compare):
        report = inspect(race, role, replay_only=True)
    with (race / "turns.jsonl").open() as src:
        different = [
            recorded["frame"]
            for choice, recorded in zip(
                report["choices"], map(json.loads, src), strict=True
            )
            if [recorded["tool"], recorded["params"]] != choice["choice"]
        ]
    expected = [r["frame"] for r in decisions] if role == "release" else []
    if different != expected:
        raise ValueError(
            f"Changes in the candidate replay disagree with its pictured edge measurements on {race.name}"
        )
    return decisions
