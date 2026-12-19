"""Classify repeated forks while replaying the selected agent's actual controls and receipts."""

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


def replay(factory, path, *, drop=None, until=None):
    with gzip.open(path) as f:
        game = json.load(f)
    mem = factory()
    logged = []
    for row in game["turns"]:
        f = row["frame"]
        board = row.get("maze_tiles") or ""
        receipt = dict(row["previous"] or {})
        if drop == f:
            receipt["dropped"] = True
        obs = SimpleNamespace(
            info={"grid_frames": row["grid_frames"]}, frame=f, last_action=receipt
        )
        mem.observe(board, row.get("hud"), obs, None, bool(board))
        issued = SimpleNamespace(tool=row["tool"], params=row["params"])
        if board and issued.tool == "press_key":
            p = mem.pairs
            key = issued.params["key"]
            charge = row["hud"]["battery"]
            choice = p.route(board, board.index("@"), board.index(">"), charge, key)
            if p.offer:
                source = p.history.get(p.offer)
                logged.append(
                    dict(
                        frame=f,
                        earlier=[source.start_frame, source.exit_frame]
                        if source
                        else None,
                        incoming=charge,
                        forecast=source.exit_charge(charge) if source else None,
                        next_minimum=source.next_room_minimum if source else None,
                        ordinary=key,
                        alternative=choice,
                    )
                )
            # The recorded participant sent the ordinary control, even at a would-be diversion.
            if choice is not None:
                p.stop()
        mem.pairs.issued(f, issued)
        if f == until:
            break
    return logged


if __name__ == "__main__":
    cls = participant(Path(sys.argv[1]).resolve())
    controls = Path(sys.argv[2]).resolve()
    print(
        json.dumps(
            {
                n: replay(cls, controls / (n + "-control-repeat") / "run.json.gz")
                for n in ("april", "september")
            },
            indent=2,
        )
    )
