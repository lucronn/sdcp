"""Independently measure the nearest stationary resource on the two original terminal pictures."""

from argparse import ArgumentParser
from collections import deque
import json
from pathlib import Path
import sys

from memory import HERE, TEN

sys.path.insert(0, str(TEN))
from audit import ledger
from camera_stream import frames


def contact_paths(board):
    start = board.index("@")
    queue = deque([start])
    previous = {start: None}
    paths = {}
    while queue:
        here = queue.popleft()
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            x, y = here % 30 + dx, here // 30 + dy
            at = 30 * y + x
            if not 0 <= x < 30 or not 0 <= y < 20 or at in previous or board[at] == "#":
                continue
            previous[at] = here
            if board[at] not in "b>":
                queue.append(at)
                continue
            route = [at]
            while route[-1] != start:
                route.append(previous[route[-1]])
            paths[at] = list(reversed(route))
    return paths


def landing(folder):
    from agent import dungeon_scene
    from dungeon_movement import pictured_hud

    (event,) = json.loads((HERE / "original-trial.json").read_bytes())["empty_ascents"]
    want = {
        r["frame"]: r for r in (event["before"][0], event["arrival"], event["next"])
    }
    shots = {}
    for row, jpeg in frames(folder / "decisions.zst", ledger(folder)):
        frame = row["frame"]
        if frame not in want:
            continue
        board, _ = dungeon_scene(jpeg)
        hud = pictured_hud(jpeg)
        assert (row["image_sha256"], hud) == (want[frame]["jpeg"], want[frame]["hud"])
        shots[frame] = ("".join(board), jpeg, hud)
    first, second = [shots[event[t]["frame"]][0] for t in ("arrival", "next")]
    assert len(first) == len(second) == 600
    assert all(
        (a not in "@b>" and b not in "@b>") or a == b for a, b in zip(first, second)
    )
    targets = {}
    for kind, uncertain in (("open", "."), ("blocked", "#")):
        combined = "".join(a if a == b else uncertain for a, b in zip(first, second))
        paths = contact_paths(combined)
        targets[kind] = [
            {
                "cell": p,
                "station": first[p],
                "moves": len(steps) - 1,
                "exit_charge": len(steps) - 1 + int(first[p] == ">"),
                "path": steps,
            }
            for p, steps in sorted(
                paths.items(),
                key=lambda kv: (len(kv[1]) + int(first[kv[0]] == ">"), kv[0]),
            )
        ]
    cheaper, dearer = (targets[k][0] for k in ("open", "blocked"))
    assert (
        cheaper["exit_charge"] == dearer["exit_charge"] == 9
        and dearer["station"] == "b"
    )
    assert event["next"]["reserves"][-1]["charge"] == dearer["exit_charge"]
    return {
        "frame_hashes": {str(f): r["jpeg"] for f, r in want.items()},
        "changed_cells": [i for i, (a, b) in enumerate(zip(first, second)) if a != b],
        "first_contacts": targets,
    }, shots


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("camera", "package", "kit", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.package.resolve() / "installed"), str(args.kit.resolve())]
    result, _ = landing(args.camera)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
