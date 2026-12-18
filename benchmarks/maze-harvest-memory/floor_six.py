"""Inspect the memory horizon at the witnessed third-attempt split, offline."""

import gzip
import json
from collections import deque

from check_policy import HERE, MazeRoomMemory, arrive, issue
from agent import dungeon_charge_plan
from results import audit


def measure():
    game = json.loads(gzip.decompress((HERE / "april/run.json.gz").read_bytes()))
    split = audit("april", HERE / "april")["third_attempt"]
    frame = split["candidate_frame"]
    rows = {r["frame"]: r for r in game["turns"]}
    board = rows[frame]["maze_tiles"]
    charge = rows[frame]["hud"]["battery"]
    player, stairs = board.index("@"), board.index(">")
    walls = bytes(c == "#" for c in board)
    batteries = tuple(i for i, c in enumerate(board) if c == "b")
    budget, first, _ = dungeon_charge_plan(walls, batteries, player, stairs, charge)
    samples = []
    for limit in (32, 64):
        memory = MazeRoomMemory()
        history = memory.reserves.harvest
        if limit != history.recent.maxlen:
            history.recent = deque(maxlen=limit)
        for f in range(4, frame + 1, 4):
            row = rows[f]
            arrive(memory, row)
            if f < frame:
                issue(memory, f, row)
        # With no reserve, route returns before consulting headings or the proposed arrow.
        assert memory.reserves.target is None and not history.replay
        normal = memory.reserves.route(board, player, stairs, charge, first, {})
        assert normal is None and not history.replay
        key = history.begin(board, budget)
        route = list(history.replay)
        if route:
            assert route[0].frame == split["earlier_candidate_frame"]
            assert len(route) - 1 == split["earlier_controls"]
            assert route[-1].charge == split["selected_exit"]["battery"]
        samples.append(
            dict(
                recent_capacity=limit,
                room_reserve=memory.reserves.target,
                normal_override=normal,
                direct_memory_lookup=key,
                observations=len(route),
                projected_exit=route[-1].charge if route else None,
            )
        )
    return dict(
        frame=frame,
        starting_charge=charge,
        stationary_exit_budget=budget,
        stationary_first=first,
        samples=samples,
    )


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
