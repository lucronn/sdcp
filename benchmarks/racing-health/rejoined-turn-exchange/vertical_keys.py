"""Count net up and down commands in earlier turns that traded scored time for clearance."""

import argparse
from collections import Counter
from pathlib import Path
import json


HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def compare():
    stripe = read(HERE.parent / "preserve-stripe-ticks" / "stripe-decisions.json")
    edges = read(HERE.parent / "clear-the-whole-turn" / "earlier-contacts.json")
    assert stripe.keys() == edges.keys()
    distinct = {}
    courses = {}
    for road, previous in stripe.items():
        events = {r["frame"]: r for r in edges[road]["events"]}
        decisions = previous["comparisons"]
        assert set(events) == {r["frame"] for r in decisions}
        courses[road] = []
        for row in decisions:
            measured = events[row["frame"]]
            assert measured["picture"] == row["picture"]
            if not measured["clear_at_a_cost"]:
                continue
            assert "EE" in measured["ordinary"] and set(measured["wider"]) == {"."}
            original, alternative = [row[k]["plan"] for k in ("ordinary", "wider")]
            assert len(original) == len(alternative) == 4
            # In the participant direction table, 3 requests up and 4 requests down.
            delta = (alternative.count(4) - alternative.count(3)) - (
                original.count(4) - original.count(3)
            )
            direction = (
                "more_down" if delta > 0 else "more_up" if delta < 0 else "same_net"
            )
            assert distinct.setdefault(row["picture"], direction) == direction
            courses[road].append(
                dict(
                    frame=row["frame"],
                    picture=row["picture"],
                    ordinary=original,
                    wider=alternative,
                    net_down_change=delta,
                )
            )
    return dict(
        distinct_pictures=dict(sorted(Counter(distinct.values()).items())),
        decisions=sum(map(len, courses.values())),
        courses=courses,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    measured = compare()
    target = HERE / "vertical-keys.json"
    if args.check:
        assert measured == read(target)
    else:
        target.write_text(json.dumps(measured, indent=2) + "\n")
    print(measured["decisions"], measured["distinct_pictures"])
