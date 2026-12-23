"""Count actual group-steering evaluations while reproducing the native trial's recorded replies."""

import argparse
from pathlib import Path
from unittest.mock import patch

from audit import HERE, read, replay, save
from choices import inspect_source


def measure(root, players):
    _, hexagon = inspect_source(players)
    original = hexagon.group_steering
    data = read(HERE / "results.json")["courses"]
    report = {}
    for name, course in data.items():
        counts = dict(
            evaluated=0, within_one_thickness=0, better_destination=0, changed_key=0
        )

        def count(stacks, incoming, thickness):
            result = original(stacks, incoming, thickness)
            nearest, lane, tone = incoming[0]
            single = hexagon.steering(stacks, lane, tone)
            counts["evaluated"] += 1
            counts["within_one_thickness"] += (
                len(incoming) > 1 and incoming[1][0] <= nearest + thickness
            )
            counts["better_destination"] += result != single
            counts["changed_key"] += (result > 0) - (result < 0) != (single > 0) - (
                single < 0
            )
            return result

        with patch.object(hexagon, "group_steering", count):
            receipt = replay(
                root / name / "evidence" / course["used"] / "trial",
                players / "trial",
                players / "kit",
                "trial",
            )
        assert (
            receipt == course["attempts"][course["used"]]["players"]["trial"]["replay"]
        )
        report[name] = counts
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("players", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    result = measure(a.root.resolve(), a.players.resolve())
    if a.check:
        assert read(HERE / "activations.json") == result
    else:
        save(HERE / "activations.json", result)
    print(result)
