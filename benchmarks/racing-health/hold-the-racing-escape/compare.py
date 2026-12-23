"""Replay a frozen player on another recording and report the exact divergent requests."""

import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from experiment import HERE, PRIOR, read
from pair import inspect
from score import parsed


def compare(case, race, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")[case]["agent"]
    )
    output = inspect(race, "player", replay_only=True)["choices"]
    rows = parsed(race, "turns.jsonl")
    changes = []
    for decision, row in zip(output, rows, strict=True):
        assert (decision["frame"], decision["image"]) == (
            row["frame"],
            row["image_sha256"],
        )
        if decision["choice"] != [row["tool"], row["params"]]:
            changes.append(
                {
                    "frame": row["frame"],
                    "image": row["image_sha256"],
                    "choice": decision["choice"],
                }
            )
    return len(rows), changes


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("case")
    for name in ("race", "player", "kit"):
        p.add_argument(name, type=Path)
    p.add_argument("--registered", action="store_true")
    a = p.parse_args()
    turns, changes = compare(
        a.case, a.race.resolve(), a.player.resolve(), a.kit.resolve()
    )
    if a.registered:
        assert turns == 599
        if a.case.startswith("up-"):
            (actual,) = changes
            target = read(PRIOR / "life-openings.json")["next_decision_after_left"][
                a.case.split("-")[1]
            ]
            assert (
                actual["frame"] == target["frame"]
                and actual["image"] == target["image"]
            )
            assert actual["choice"] == [
                "sequence",
                {
                    "steps": [
                        {"keys": ["ArrowUp"], "duration_frames": 4},
                        {"keys": [], "duration_frames": 0},
                    ]
                },
            ]
        else:
            assert not changes
    import json

    print(json.dumps({"case": a.case, "turns": turns, "changes": changes}))
