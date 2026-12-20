"""Observe the real room LRU during the full April navigator replay with normal GC."""

import gc
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from capture import REFERENCE
from measure import Lifetimes


def observe(repo, runtime, sdk):
    base = repo / REFERENCE
    archive = base / "three-move-detour/fresh-boards"
    replay = runpy.run_path(str(base / "qualification/partial-readings/replay.py"))
    sys.path[:0] = [str(runtime.resolve()), str(sdk.resolve())]
    import agent

    identity = sha256((runtime / "agent.py").read_bytes()).hexdigest()
    cache = agent.flower_intercept_board
    navigator = agent.DungeonNavigator
    rooms = {}
    lifetime = Lifetimes()
    frame = 0

    class Framed(navigator):
        def step(self, observation, **kwargs):
            nonlocal frame
            frame = observation.frame
            return super().step(observation, **kwargs)

    def observed(layout):
        entry = cache(layout)
        level = rooms.setdefault(bytes(layout), len(rooms))
        lifetime.board(level, entry[1], frame)
        return entry

    agent.DungeonNavigator = Framed
    agent.flower_intercept_board = observed
    try:
        with replay["archived_inputs"](
            archive / "april-11-parent.tar.xz",
            archive / "opening-required.tar.xz",
            optical_opening=True,
        ) as saved:
            assert gc.isenabled()
            gc.collect()
            before = [s["collections"] for s in gc.get_stats()]
            result = replay["replay_decisions"](
                agent, identity, saved, sdk, 8000, optical_opening=True
            )
            remaining = lifetime.live_retired()
            counts = [
                s["collections"] - a
                for s, a in zip(gc.get_stats(), before, strict=True)
            ]
            gc.collect()
            after = lifetime.live_retired()
    finally:
        agent.DungeonNavigator = navigator
        agent.flower_intercept_board = cache
    assert result["status"] == "matched" and after == 0
    return dict(
        agent=identity,
        control_digest=result["controls_sha256"],
        turns=result["matching_turns"],
        evictions=len(lifetime.retired),
        samples=lifetime.samples,
        retired_at_end=remaining,
        retired_after_collection=after,
        collections_by_generation=counts,
        thresholds=gc.get_threshold(),
    )


if __name__ == "__main__":
    print(json.dumps(observe(*map(Path, sys.argv[1:])), indent=2))
