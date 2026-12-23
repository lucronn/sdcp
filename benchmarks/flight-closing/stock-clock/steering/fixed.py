"""Replay both steering policies on the same archived flight camera and verify delivered movement."""

from argparse import ArgumentParser
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys

from analyze import photo, read, steering, turns
from trial import digest


def load_player(root, name, identity):
    path = root / name / "source/agent.py"
    assert digest(path) == identity[name]["agent"]
    spec = importlib.util.spec_from_file_location(name + "_flight_agent", path)
    model = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = model
    spec.loader.exec_module(model)
    return model.Agent()


def compare(game, released, trial, losses):
    originals = turns(game)
    changed = Counter()
    totals = Counter()
    first = {}
    route_changes = Counter()
    first_route_split = None
    last_time = -10
    released.reset_flight()
    trial.reset_flight()
    for row in originals:
        jpeg = photo(game / "decision-pictures", row["image_sha256"])
        recent = .15 <= row["seconds"] - last_time <= .25
        last_time = row["seconds"]
        previous_corners = (released.corner, trial.corner)
        a, b = (player.choose(jpeg, {"game_id": "asteroid_capitalist"}, consecutive=recent)
                for player in (released, trial))
        assert sorted(a.keys) == steering(row)
        assert a.reason == b.reason and a.point == b.point and released.last_ship == trial.last_ship
        if a.reason == "Play":
            category = "menu"
        elif trial.missing == 0:
            category = "visible"
        else:
            category = "missing"
            assert not b.keys
        totals[category] += 1
        if released.corner != trial.corner:
            route_changes[category] += 1
            if first_route_split is None:
                first_route_split = {"frame": row["frame"], "seconds": row["seconds"], "category": category,
                                     "previous": previous_corners, "released": released.corner, "trial": trial.corner,
                                     "jpeg": row["image_sha256"]}
        if sorted(a.keys) != sorted(b.keys):
            changed[category] += 1
            if category == "visible" and (previous_corners[0] != previous_corners[1] or released.corner != trial.corner):
                route_changes["different_visible_movement_and_waypoint"] += 1
            if row["frame"] in losses:
                changed["first_picture_of_one_ship_loss"] += 1
            if category not in first:
                first[category] = {"frame": row["frame"], "seconds": row["seconds"], "jpeg": row["image_sha256"],
                                   "released": sorted(a.keys), "trial": sorted(b.keys)}
    return {"decisions": len(originals), "released_steering_reproduced": len(originals),
            "same_position_and_point_choice": len(originals), "observations": dict(totals),
            "steering_changed": dict(changed), "first_change": first,
            "differing_waypoints": dict(route_changes), "first_waypoint_split": first_route_split}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("trial_root", "flight", "verified_losses"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--candidate", choices=("trial", "waypoint"), default="trial")
    args = cli.parse_args()
    root = args.trial_root.resolve()
    sys.path.insert(0, str(root / "released/source"))
    identity = read(root / ("waypoint-identity.json" if args.candidate == "waypoint" else "identity.json"))
    a, b = (load_player(root, name, identity) for name in ("released", args.candidate))
    losses = {event["first"]["frame"] for event in read(args.verified_losses)["events"]}
    result = compare(args.flight, a, b, losses)
    if args.candidate == "waypoint":
        assert "visible" not in result["steering_changed"] and not result["differing_waypoints"]
    print(json.dumps(result, indent=2))
