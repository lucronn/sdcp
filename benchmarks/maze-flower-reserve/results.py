"""Verify whether a spent reserve exception matched both its measured price and its action."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "maze-flower-arrivals"
sys.path.insert(0, str(PARENT))
from evaluate import report
from score import first_moves


def check_budget(event, events, row, miss):
    floor = event["reserve"] or 1
    expenses = [
        e
        for e in events
        if e["kind"] == "reserve_step" and e["frame"] == event["frame"]
    ]
    if miss >= floor:
        assert not expenses
        return
    (spent,) = expenses
    board, charge = row["maze_tiles"], row["hud"]["battery"]
    ordinary = first_moves(board, charge)[event["ordinary"]]
    with_flower = first_moves(board, min(49, charge + 10))[event["key"]]
    assert spent["recorded"] and spent["key"] == event["key"]
    assert (
        spent["ordinary_exit"],
        spent["miss_exit"],
        spent["conditional_exit"],
        spent["reserve"],
    ) == (ordinary, miss, with_flower, floor)
    assert 0 < miss < floor <= ordinary <= miss + 2 and floor <= with_flower
    (trace,) = [
        e
        for e in events
        if e["kind"] == "live_dispatch"
        and e["frame"] == event["frame"]
        and e["alternative"] == event["key"]
        and e["identity"]["ordinary"] == event["ordinary"]
    ]
    assert (
        trace["delivered_request"] == event["key"]
        and trace["witnesses"] == event["witnesses"]
    )
    assert trace["required_reserve"] == floor
    other = {
        e["frame"]
        for e in events
        if e["kind"] == "live_dispatch" and e["identity"] == trace["identity"]
    }
    assert sum(e["kind"] == "reserve_step" and e["frame"] in other for e in events) == 1


if __name__ == "__main__":
    print(
        json.dumps(
            report(
                study=HERE,
                parent_study=PARENT,
                patch="reserve-step.patch",
                check_budget=check_budget,
            ),
            indent=2,
        )
    )
