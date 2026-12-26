"""Compare a read at the last confirmed layout to the actual selected result. Never act on the probe."""

from hashlib import sha256
import json
from pathlib import Path
import sys

study, package, kit, camera, dest = map(Path, sys.argv[1:])
sys.path[:0] = [str(package / "installed"), str(kit), str(study)]
import agent
from measure import one

original_grid = agent.sliding_geometry
original_observe = agent.SlidingPuzzle.observed_board
original_step = agent.Agent.step
queries = 0
frame = None
ledger = []


def grid(*args):
    global queries
    queries += 1
    return original_grid(*args)


def step(player, obs, tools):
    global frame
    frame = obs.frame
    return original_step(player, obs, tools)


def observe(player, image, now):
    active, confirmed = player.geometry, player.confirmed_geometry
    previous = queries
    decided = original_observe(player, image, now)
    if queries != previous and confirmed is not None and confirmed != active:
        peek = agent.sliding_board(image, confirmed)
        ledger.append(
            dict(
                frame=frame,
                peek=peek,
                actual=decided,
                confirmed=confirmed,
                selected=player.geometry,
                pending=player.pending_recovery,
            )
        )
    return decided


agent.Agent.step = step
agent.sliding_geometry = grid
agent.SlidingPuzzle.observed_board = observe
summary = one(package, kit, camera)
assert summary["matches_live"] == summary["turns"]
positive = [r for r in ledger if r["peek"] is not None]
data = dict(
    camera=camera.name,
    turns=summary["turns"],
    digest=summary["response_digest"],
    requests=queries,
    eligible=len(ledger),
    positive=len(positive),
    same_values=sum(r["peek"] == r["actual"] for r in positive),
    original_waited=sum(r["actual"] is None for r in positive),
    different_values=sum(
        r["actual"] is not None and r["peek"] != r["actual"] for r in positive
    ),
    same_geometry_and_values=sum(
        r["peek"] == r["actual"] and r["selected"] == r["confirmed"] for r in positive
    ),
    rows=ledger,
)
dest.parent.mkdir(exist_ok=True)
dest.write_text(json.dumps(data, separators=(",", ":")) + "\n")
print({k: v for k, v in data.items() if k not in ("rows", "digest")}, flush=True)
