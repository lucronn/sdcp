"""Check the reserve-triggered movement on every recorded stock decision."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

from loss import HERE
from analyze import photo, read, steering, turns
from fixed import load_player
from read import pictured_reserves


def replay(root, game, losses):
    sys.path.insert(0, str(root / "released/source"))
    from agent import game_frame
    identity = read(root / "identity.json")
    released, trial = (load_player(root, arm, identity) for arm in ("released", "loss"))
    confirmed_drops = {event["first"]["frame"] for event in read(losses)["events"]}
    history = Counter()
    previous_time = -1
    last_visible = None
    for row in turns(game):
        jpeg = photo(game / "decision-pictures", row["image_sha256"])
        consecutive = .15 <= row["seconds"] - previous_time <= .25
        previous_time = row["seconds"]
        a, b = (player.choose(jpeg, {"game_id": "asteroid_capitalist"}, consecutive=consecutive)
                for player in (released, trial))
        assert sorted(a.keys) == steering(row) and a.point == b.point and a.reason == b.reason
        assert released.corner == trial.corner and released.last_ship == trial.last_ship
        history["reproduced"] += 1
        count = pictured_reserves(game_frame(jpeg)[0])
        if a.reason == "Play":
            last_visible = None
        elif released.missing == 0 and count is not None:
            last_visible = count
        inhibit = (a.reason != "Play" and released.missing > 0 and last_visible is not None
                   and count is not None and count < last_visible)
        assert b.keys == (() if inhibit else a.keys)
        if a.keys != b.keys:
            history["changed"] += 1
            history["confirmed_first_loss_changes"] += row["frame"] in confirmed_drops
        elif a.keys and released.missing > 0:
            history["retained_movement_while_missing"] += 1
    return dict(history)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("root", "flight", "losses"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(replay(args.root.resolve(), args.flight.resolve(), args.losses.resolve()), indent=2))
