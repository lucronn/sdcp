"""Run the frozen contestant's flower memory on the original delivered picture readings and actions."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def participant(runtime):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == ids["candidate_agent"]
    )
    sys.path.insert(0, str(runtime))
    from agent import MazeRoomMemory

    return MazeRoomMemory


def replay(factory, ledger, *, missing=None, stop=None):
    with gzip.open(ledger) as f:
        rows = json.load(f)["turns"]
    return replay_turns(factory, rows, missing=missing, stop=stop)


def replay_turns(factory, rows, *, missing=None, stop=None):
    memory = factory()
    decisions = []
    for row in rows:
        frame = row["frame"]
        cells = row.get("maze_tiles") or ""
        ticket = dict(row["previous"] or {})
        if frame == missing:
            ticket["dropped"] = True
        obs = SimpleNamespace(
            frame=frame,
            info=dict(grid_frames=row.get("grid_frames")),
            last_action=ticket,
        )
        memory.observe(cells, row.get("hud"), obs, None, bool(cells))
        action = SimpleNamespace(tool=row["tool"], params=row["params"])
        direction = action.params.get("key") if action.tool == "press_key" else None
        if direction:
            choice = memory.arrivals.route(cells, direction, memory.reserves.target)
            if choice:
                landing = memory.arrivals.landing
                _, first, second, _, neighbor = memory.arrivals.intercept
                decisions.append(
                    dict(
                        frame=frame,
                        witnesses=[first, second],
                        ordinary=direction,
                        alternative=choice,
                        player=landing.player,
                        neighbor=neighbor,
                        starting_charge=landing.now.charge,
                        nutrients=landing.now.food,
                        floor=landing.now.floor,
                    )
                )
        if stop == frame:
            return decisions, memory
        # The ledger contains ordinary controls even at would-be interceptions.
        memory.arrivals.intercept = None
        memory.pairs.issued(frame, action)
        memory.arrivals.issued(frame, memory.pairs.key)
    return decisions, memory


if __name__ == "__main__":
    factory = participant(Path(sys.argv[1]).resolve())
    parent = Path(sys.argv[2])
    reports = {
        day: replay(factory, parent / day / "run.json.gz")[0]
        for day in ("april", "september")
    }
    if len(sys.argv) == 4:
        for ledger in sorted(Path(sys.argv[3]).glob("*/selected/turns.jsonl.gz")):
            with gzip.open(ledger) as stream:
                rows = [json.loads(line) for line in stream]
            for row in rows:
                row["maze_tiles"] = row["observed_board"]
                row["hud"] = row["observed_counters"]
            reports[ledger.parents[1].name] = {
                "decisions_replayed": len(rows),
                "boards_with_counters": sum(
                    bool(r["hud"]) and len(r["maze_tiles"] or "") == 600 for r in rows
                ),
                "offers": replay_turns(factory, rows)[0],
            }
    print(json.dumps(reports, indent=2))
