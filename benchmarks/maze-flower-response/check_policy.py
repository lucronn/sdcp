"""Exercise the frozen participant with the selected player's actual actions on both boards."""

import copy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

BASE = Path(__file__).resolve().parent


def replay(path, pilot, inspect=None):
    with gzip.open(path) as stream:
        rows = json.load(stream)["turns"]
    memory = pilot.LocalFlowerResponses()
    offers = []
    first = None
    previous = -1
    for row in rows:
        frame, receipt = row["frame"], row["previous"] or {}
        board, hud = row.get("maze_tiles") or "", row.get("hud") or {}
        clean = (previous + 4 == frame and receipt.get("ok") is True and receipt.get("frame") == frame
                 and not any(receipt.get(k) for k in ("dropped", "error", "notice", "replaced")))
        previous = frame
        memory.observe(board, hud, frame, receipt, clean, board.count("@") == board.count(">") == 1)
        ordinary = row["params"].get("key")
        if inspect is not None and ordinary in memory.axes:
            inspect(memory, row, ordinary)
        predicted = memory.route(board, ordinary, None)
        if predicted:
            offers.append(memory.last_offer)
            if first is None:
                first = copy.deepcopy(memory), board, ordinary
        memory.issued(frame, SimpleNamespace(tool=row["tool"], params=row["params"]))
    conflicts = sum(direction is None for direction, visits in memory.history.values())
    return offers, first, conflicts


def verify(runtime, april, september):
    ids = json.loads((BASE / "identity.json").read_bytes())
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == ids["candidate_agent"]
    sys.path.insert(0, str(runtime))
    import agent

    choices, first, april_conflicts = replay(april, agent)
    september_choices, _, september_conflicts = replay(september, agent)
    assert april_conflicts and september_conflicts
    assert first and choices[0]["frame"] == 3416
    memory, board, ordinary = first
    offer = choices[0]
    assert (ordinary, offer["key"], offer["witnesses"]) == ("ArrowDown", "ArrowLeft", [968, 3152])
    assert (offer["ordinary_exit"], offer["trial_exit"]) == (18, 20)
    assert memory.route(board, ordinary, 20) == "ArrowLeft" and memory.route(board, ordinary, 20, True) is None
    assert memory.route(board, ordinary, 42, True) == "ArrowLeft"
    assert memory.last_offer["best_if_short"] == memory.last_offer["trial_exit"] == 20
    a, hold, now = tuple(memory.recent)[-3:]
    context = memory.context(a, hold, now)
    signature, sign = memory.signature(context, "ArrowLeft")
    direction, witnesses = memory.history[signature]
    assert sign != 0 or direction[1] == 0
    only, unused = list(witnesses)[:2]
    memory.history[signature] = direction, {only:witnesses[only]}
    assert memory.route(board, ordinary, None) is None
    memory.history[signature] = direction, {only:witnesses[only], now.visit:witnesses[unused]}
    assert memory.route(board, ordinary, None) is None
    memory.history[signature] = None, {}
    assert memory.route(board, ordinary, None) is None
    memory.history[signature] = direction, witnesses
    assert memory.route(board, ordinary, None) == "ArrowLeft"
    hud = dict(floor=now.floor, battery=now.charge, nutrients=now.food, score=now.floor*now.food)
    memory.issued(now.frame, SimpleNamespace(tool="press_key", params={"key": ordinary}))
    memory.observe(board, hud, now.frame + 4, {"tool":"press_key", "ok":False}, False, True)
    assert len(memory.recent) == 1 and memory.route(board, ordinary, None) is None
    return {"april":choices, "september":september_choices,
            "conflicting_or_symmetric_signatures":{"april":april_conflicts,"september":september_conflicts},
            "checked": ["actual outgoing arrow", "two past visits", "same-visit rejection",
                        "contradictory response", "stationary cost", "attainable reserve",
                        "globally best exit under a shortage", "lost receipt"]}


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
