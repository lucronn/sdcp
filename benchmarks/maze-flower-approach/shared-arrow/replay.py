"""Replay the trial's maze player on the original decision JPEGs and action receipts."""

import json
import sys
from argparse import ArgumentParser
from collections import deque
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from measure import picture
from play import CASES


def check_paths(board, pair, *, allow_tied_paths=False):
    """Independent reverse BFS from each pictured flower destination."""
    width = 30
    steps = ((0, -1, "ArrowUp"), (0, 1, "ArrowDown"), (-1, 0, "ArrowLeft"), (1, 0, "ArrowRight"))

    def neighbors(cell):
        y, x = divmod(cell, width)
        for dx, dy, key in steps:
            nx, ny = x + dx, y + dy
            if 0 <= nx < width and 0 <= ny < len(board) // width:
                n = ny * width + nx
                if board[n] != "#":
                    yield n, key

    evidence = []
    for dest in [pair.flower, *(n for n, _ in neighbors(pair.flower))]:
        assert board[dest] != ">"
        distance = {dest: 0}
        queue = deque([dest])
        while queue:
            pos = queue.popleft()
            for n, _ in neighbors(pos):
                if n not in distance and board[n] != ">":
                    distance[n] = distance[pos] + 1
                    queue.append(n)
        options = [
            key for n, key in neighbors(pair.middle) if distance.get(n) == distance[pair.middle] - 1
        ]
        assert pair.second_key in options
        if not allow_tied_paths:
            assert len(options) == 1
        evidence.append(
            {"destination": dest, "steps_from_middle": distance[pair.middle], "arrows": options}
        )
    return evidence


def replay(folder, registry, seconds):
    with (folder / "turns.jsonl").open() as ledger:
        pictures = ((row, picture(folder, row["frame"]).read_bytes()) for row in map(json.loads, ledger))
        return replay_decisions(pictures, registry, seconds)


def replay_decisions(pictures, registry, seconds, *, allow_tied_paths=False):
    import agent

    nav = agent.DungeonNavigator()
    flower_pair = getattr(agent, "DungeonFlowerPair", ())
    info = {k: registry[k] for k in ("controls", "description")}
    info.update(width=1600, height=1000, grid_frames=4, fps=20)
    events = []
    turns = 0
    for row, raw in pictures:
        frame = row["frame"]
        assert sha256(raw).hexdigest() == row["image_sha256"]
        # The organizer rounds this clock independently. One lost fraction of a
        # frame can drop the last affordable stair move at the deadline.
        info["remaining_s"] = round(max(0.0, seconds - row["seconds"]), 2)
        obs = SimpleNamespace(
            frame=frame, elapsed_s=row["seconds"], info=info, image=raw, last_action=row["previous"]
        )
        old = nav.corridor
        action = nav.step(obs)
        assert action and (action.tool, action.params) == (row["tool"], row["params"]), (
            frame,
            action,
            row["params"],
        )
        pair = nav.corridor
        if isinstance(old, flower_pair):
            event = events[-1]
            if frame == old.frame + 4 and old.sent:
                event["sent"] = frame
            if frame == old.frame + 8 and old.saw_middle:
                event["middle_seen"] = frame
                event["flower_at_destination"] = old.harvest
            if old is not pair:
                event["closed"] = frame
                event["outcome"] = (
                    ("harvest" if old.harvest else "walk")
                    if (old.saw_middle and frame == old.frame + 12 and nav.corridor_retry < frame)
                    else "abandoned"
                )
        if isinstance(pair, flower_pair) and pair is not old:
            events.append(
                {
                    "start": frame,
                    "first": row["key"],
                    "second": pair.second_key,
                    "player": pair.state[1],
                    "middle": pair.middle,
                    "end": pair.end,
                    "flower": pair.flower,
                    "paths": check_paths(row["maze_tiles"], pair, allow_tied_paths=allow_tied_paths),
                }
            )
        turns += 1
    return {"matched_turns": turns, "pairs": events}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("installed", "kit", "runs", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.installed.resolve()), str(args.kit.resolve())]
    registry = json.loads((args.kit / "games.json").read_text())["games"]["blarglike"]
    results = {
        case: replay(args.runs / (case + "-trial"), registry, seconds)
        for case, (_, seconds) in CASES.items()
    }
    args.output.write_text(json.dumps(results, indent=2) + "\n")
    for case, run in results.items():
        print(case, run["matched_turns"], [event.get("outcome", "unfinished") for event in run["pairs"]])
