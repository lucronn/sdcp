"""Capture the forecast requests made before the selected navigator's first differing move."""

import argparse
import gzip
import json
import runpy
import sys
from hashlib import sha256
from pathlib import Path

REFERENCE = Path(
    "benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue"
)
BOARDS = ("april-11", "june-08")


def capture(repo, runtime, sdk, board):
    base = repo / REFERENCE
    archived = base / "three-move-detour/fresh-boards"
    source = archived / (board + "-parent.tar.xz")
    opening = archived / "opening-required.tar.xz"
    helper = runpy.run_path(str(base / "qualification/partial-readings/replay.py"))
    sys.path[:0] = [str(runtime.resolve()), str(sdk.resolve())]
    import agent

    identity = sha256((runtime / "agent.py").read_bytes()).hexdigest()
    layouts, index, calls = [], {}, []
    original_board = agent.flower_intercept_board
    navigator = agent.DungeonNavigator
    frame = 0

    class ObservedNavigator(navigator):
        def step(self, observation, **kwargs):
            nonlocal frame
            frame = observation.frame
            return super().step(observation, **kwargs)

    def observe(layout):
        key = bytes(layout).hex()
        if key not in index:
            index[key] = len(layouts)
            layouts.append(key)
        room = index[key]
        walks, forecast = original_board(layout)
        calls.append(["board", frame, room])

        class Rows:
            def __getitem__(self, cell):
                row = walks[cell]
                calls.append(["walk", frame, room, cell, list(map(list, row))])
                return row

        def score(destination, flower, remaining):
            value = forecast(destination, flower, remaining)
            calls.append(
                ["score", frame, room, destination, flower, remaining, value.hex()]
            )
            return value

        return Rows(), score

    agent.DungeonNavigator = ObservedNavigator
    agent.flower_intercept_board = observe
    try:
        with helper["archived_inputs"](source, opening, optical_opening=True) as run:
            result = helper["replay_decisions"](
                agent,
                identity,
                run,
                sdk,
                8000,
                measure_images=True,
                optical_opening=True,
            )
    finally:
        agent.DungeonNavigator = navigator
        agent.flower_intercept_board = original_board
    assert result["status"] in ("matched", "different_action"), result
    if board == "april-11":
        assert result["matching_turns"] == 2000 and result["status"] == "matched"
    last = result["matching_turns"] * 4
    calls = [row for row in calls if row[1] <= last]
    layouts = layouts[: 1 + max((row[2] for row in calls), default=-1)]
    result.pop(
        "notebook"
    )  # The helper labels this argument; the runner binds the loaded source below.
    return dict(
        archive_sha256=sha256(source.read_bytes()).hexdigest(),
        opening_sha256=sha256(opening.read_bytes()).hexdigest(),
        replay=result,
        layouts=layouts,
        calls=calls,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "runtime", "sdk", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("board", choices=BOARDS)
    a = p.parse_args()
    data = capture(a.repo, a.runtime, a.sdk, a.board)
    a.output.write_bytes(
        gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
    )
