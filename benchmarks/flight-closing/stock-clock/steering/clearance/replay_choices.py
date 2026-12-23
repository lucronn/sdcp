"""Replay the frozen navigation on identical camera pictures and count actual reversals."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze import photo, read, steering, turns
from fixed import load_player


def compare(stage, game, recorded="released", losses=()):
    sys.path.insert(0, str(stage / "released/source"))
    identity = read(stage / "identity.json")
    released, trial = (load_player(stage, name, identity) for name in ("released", "clearance"))
    model = sys.modules[trial.__class__.__module__]
    changed = []
    eligible = []
    last_time = None
    rows = turns(game)
    for row in rows:
        raw = photo(game / "decision-pictures", row["image_sha256"])
        consecutive = last_time is not None and 0.15 <= row["seconds"] - last_time <= 0.25
        last_time = row["seconds"]
        prev = trial.last_marks
        old, new = (
            player.choose(raw, {"game_id": "asteroid_capitalist"}, consecutive=consecutive)
            for player in (released, trial)
        )
        assert old.point == new.point and old.reason == new.reason and released.corner == trial.corner
        assert released.last_ship == trial.last_ship and released.missing == trial.missing
        expected = old if recorded == "released" else new
        assert sorted(expected.keys) == steering(row)
        if consecutive and prev is not None and trial.last_marks is not None and old.keys:
            eligible.append(row["frame"])
        if new.keys == old.keys:
            continue
        assert consecutive and prev is not None and trial.last_marks is not None and trial.missing == 0
        dx = int("d" in old.keys) - int("a" in old.keys)
        dy = int("s" in old.keys) - int("w" in old.keys)
        distances = [
            model.flight_sector_clearance(marks, x, y)
            for marks, x, y in ((prev, dx, dy), (trial.last_marks, dx, dy), (trial.last_marks, -dx, -dy))
        ]
        assert distances[1] <= 28 and distances[0] - distances[1] >= 6 and distances[2] - distances[1] >= 8
        changed.append(
            {
                "frame": row["frame"],
                "seconds": row["seconds"],
                "picture": row["image_sha256"],
                "ship": list(trial.last_ship),
                "original": list(old.keys),
                "changed": list(new.keys),
                "previous_forward": round(distances[0], 2),
                "current_forward": round(distances[1], 2),
                "current_reverse": round(distances[2], 2),
            }
        )
    changed_frames = {r["frame"] for r in changed}
    eligible = set(eligible)
    preceding = {f - offset for f in losses for offset in (4, 8)}
    return {
        "decisions": len(rows),
        "eligible": len(eligible),
        "reversals": len(changed),
        "first": changed[0] if changed else None,
        "changes": changed,
        "confirmed_losses": len(losses),
        "loss_with_earlier_reversal": sum(bool({f - 4, f - 8} & changed_frames) for f in losses),
        "loss_with_earlier_eligible_movement": sum(bool({f - 4, f - 8} & eligible) for f in losses),
        "eligible_with_loss_in_next_two_decisions": len(eligible & preceding),
        "reversals_with_loss_in_next_two_decisions": len(changed_frames & preceding),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("game", type=Path)
    cli.add_argument("--losses", type=Path)
    cli.add_argument("--course", choices=("stock", "course_b"))
    cli.add_argument("--recorded", choices=("released", "clearance"), default="released")
    args = cli.parse_args()
    losses = (
        [event["first_lower_frame"] for event in read(args.losses)[args.course]["events"]]
        if args.losses
        else []
    )
    print(json.dumps(compare(args.stage.resolve(), args.game.resolve(), args.recorded, losses), indent=2))
