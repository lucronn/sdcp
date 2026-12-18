"""Test the staged notebook's route and arrival against real public maze observations."""

from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def observe(frame, tool="press_key", **overrides):
    receipt = dict(
        frame=frame, ok=True, tool=tool, run_frame=frame - 3, received_frame=frame - 3
    )
    receipt.update(overrides)
    return SimpleNamespace(
        frame=frame,
        last_action=receipt,
        info=dict(
            fps=20, grid_frames=4, width=1280, height=720, remaining_s=120 - frame / 20
        ),
    )


def state(board, hud):
    return hud["floor"], board.index("@"), hud["nutrients"], hud["battery"]


def historical(agent, root):
    cases = {}
    for month in ("march", "june"):
        run = json.loads(gzip.decompress((root / (month + ".json.gz")).read_bytes()))
        rows = run["turns"]
        found = []
        for i, row in enumerate(rows[:-4]):
            board = row["raw"]
            hud = row["hud"]
            key = row["params"].get("key")
            if (
                not hud
                or key not in agent.DUNGEON_KEYS
                or board.count("@") != 1
                or board.count(">") != 1
            ):
                continue
            obs = observe(row["frame"])
            if hud["score"] != hud["floor"] * hud["nutrients"]:
                continue
            pair = agent.dungeon_stair_pair(obs, board, state(board, hud), key, 5)
            if not pair:
                continue
            next_rows = rows[i + 1 : i + 5]
            expected = (
                next_rows[0]["tool"] == "skip"
                and next_rows[0]["raw"] == board
                and next_rows[1]["params"].get("key") == pair.second_key
                and next_rows[1]["raw"].find("@") == pair.middle
                and (next_rows[3]["hud"] or {}).get("floor") == hud["floor"] + 1
            )
            found.append(
                dict(
                    frame=row["frame"],
                    picture=row["image_sha256"],
                    floor=hud["floor"],
                    middle=pair.middle,
                    stairs=pair.end,
                    ordinary_wait_and_arrival=expected,
                )
            )
        cases[month] = found
    return cases


def check(agent, root, cases):
    mo = next(
        m
        for m, items in cases.items()
        if any(x["ordinary_wait_and_arrival"] for x in items)
    )
    case = next(x for x in cases[mo] if x["ordinary_wait_and_arrival"])
    rows = json.loads(gzip.decompress((root / (mo + ".json.gz")).read_bytes()))["turns"]
    i = next(i for i, r in enumerate(rows) if r["frame"] == case["frame"])
    a, b, m, _, end = rows[i : i + 5]
    frame = a["frame"]
    obs = observe(frame)
    key = a["params"]["key"]
    board = a["raw"]
    hud = a["hud"]
    st = state(board, hud)

    def plan(cells=board, s=st, o=obs, k=key):
        return agent.dungeon_stair_pair(o, cells, s, k, 5)

    pair = plan()
    assert pair and pair.end == board.index(">") and m["raw"][pair.middle] == "@"
    for remaining in (None, 0, 0.4, 0.6, float("nan")):
        wrong = deepcopy(obs)
        wrong.info["remaining_s"] = remaining
        assert plan(o=wrong) is None
    for name, val in [("fps", 10), ("grid_frames", 2), ("height", 0)]:
        wrong = deepcopy(obs)
        wrong.info[name] = val
        assert plan(o=wrong) is None
    assert plan(s=(*st[:3], 25)) is None
    for mark in ("b", "f", "#", "?"):
        changed = list(board)
        changed[pair.middle] = mark
        assert plan(changed) is None
    # Prove the local flower and stationary battery guards each refuse a tempting direct exit.
    custom = list("#" * 600)
    custom[310:313] = ["@", ".", ">"]
    custom[281] = "."
    assert plan(custom, (3, 310, 4, 35), k="ArrowRight") is not None
    for mark in ("f", "b"):
        custom[281] = mark
        assert plan(custom, (3, 310, 4, 35), k="ArrowRight") is None

    def nav():
        n = agent.DungeonNavigator()
        n.corridor = plan()
        return n

    def first(n):
        return n.stair_action(observe(frame + 4), b["raw"], b["hud"])

    for bad in (
        dict(ok=False),
        dict(dropped=["key"]),
        dict(notice="restart"),
        dict(error="timeout"),
        dict(replaced=True),
        dict(run_frame=frame),
        dict(received_frame=frame + 5),
        dict(tool="skip"),
    ):
        n = nav()
        assert (
            n.stair_action(observe(frame + 4, **bad), b["raw"], b["hud"]) == "skip"
            and n.corridor is None
        )
    n = nav()
    assert first(n) == pair.second_key and n.pending_move is None
    assert (
        n.stair_action(observe(frame + 8), m["raw"], m["hud"]) == "skip"
        and n.corridor.saw_middle
    )
    assert (
        n.stair_action(observe(frame + 12, "skip"), end["raw"], end["hud"]) is None
        and n.corridor is None
    )
    for bad in (
        dict(end["hud"], floor=st[0]),
        dict(end["hud"], battery=st[3]),
        dict(end["hud"], nutrients=st[2] + 1),
    ):
        n = nav()
        first(n)
        n.stair_action(observe(frame + 8), m["raw"], m["hud"])
        assert (
            n.stair_action(observe(frame + 12, "skip"), end["raw"], bad) == "skip"
            and n.corridor is None
        )
    n = nav()
    first(n)
    assert (
        n.stair_action(observe(frame + 8), board, hud) == "skip" and n.corridor is None
    )
    n = nav()
    first(n)
    assert (
        n.stair_action(observe(frame + 12, "skip"), end["raw"], end["hud"]) == "skip"
        and n.corridor is None
    )
    n = nav()
    o = observe(frame + 4)
    o.info["width"] += 1
    assert n.stair_action(o, b["raw"], b["hud"]) == "skip" and n.corridor is None
    return case


if __name__ == "__main__":
    trial, root, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(trial))
    import agent

    cases = historical(agent, root)
    print(
        {
            k: (len(v), sum(x["ordinary_wait_and_arrival"] for x in v))
            for k, v in cases.items()
        }
    )
    first = check(agent, root, cases)
    output.write_text(json.dumps(dict(cases=cases, checked=first), indent=2) + "\n")
