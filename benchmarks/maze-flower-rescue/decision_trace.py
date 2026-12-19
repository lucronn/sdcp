"""Replay the pinned selected player and record which policy supplied each floor-49 arrow."""

from hashlib import sha256
from pathlib import Path
import functools
import json
import sys

runtime, official, benchmarks = map(Path, sys.argv[1:])
identity = json.loads((benchmarks / "maze-next-refill/identity.json").read_bytes())
assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == identity["selected_agent"]
sys.path[:0] = [str(runtime), str(official), str(benchmarks / "maze-retry-stairs")]
import agent
from replay import replay

stamp = None
records = []
step = agent.DungeonNavigator.step


def trace_step(self, obs, **kwargs):
    global stamp
    stamp = obs.frame
    result = step(self, obs, **kwargs)
    if 7064 <= stamp <= 7120 and result.tool == "press_key":
        records.append(
            dict(
                frame=stamp,
                stage="issued",
                key=result.params["key"],
                charge_policy=self.active_charge_route,
            )
        )
    return result


agent.DungeonNavigator.step = trace_step


def trace(obj, attr, label):
    orig = getattr(obj, attr)

    @functools.wraps(orig)
    def traced(*a, **kw):
        result = orig(*a, **kw)
        if 7064 <= stamp <= 7120:
            entry = dict(frame=stamp, stage=label, value=result)
            if label == "reserves":
                entry.update(target=a[0].target, proposed=a[5])
            if label == "rescue":
                entry.update(minimum=kw.get("minimum_chance"))
            records.append(entry)
        return result

    setattr(obj, attr, traced)


for obj, attr, label in [
    (agent.BloomChase, "decide", "chase"),
    (agent, "bloom_parity_move", "parity"),
    (agent, "rescue_flower", "rescue"),
    (agent.DungeonReversals, "route", "reverse"),
    (agent.MazeReserves, "route", "reserves"),
]:
    trace(obj, attr, label)
p = benchmarks / "maze-flower-response/july-control"
report = replay(agent.DungeonNavigator(), p, [p])
assert report["matched"] == 2999
print(json.dumps(dict(replay=report, stages=records), indent=2))
