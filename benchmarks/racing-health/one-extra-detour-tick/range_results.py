"""Replay every paired road and enforce the registered clean finish and actual right turn."""

from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LAST = HERE.parent / "fractional-car-health"
sys.path.insert(0, str(LAST))
from road_results import measure, qualification, read, save


def decision(attempts, courses):
    q = qualification(attempts, courses, extra_studies=(LAST,))
    row = attempts[q["chosen"]["corner2"]]["corner2"]
    event = row["first_turn"]
    q["checks"]["ordinary_right_at_396"] = bool(
        event
        and event["frame"] == 396
        and event["accepted"]["trial"] == [["ArrowRight"]] * 4
    )
    q["checks"]["clean_target_at_least_665"] = (
        row["trial"]["total"] >= 665 and not row["trial"]["crash_frames"]
    )
    q["qualifies_for_stock"] = all(q["checks"].values())
    return q


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("archives", "source", "kit"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = measure(
        args.archives.resolve(),
        args.source.resolve(),
        args.kit.resolve(),
        study=HERE,
        decision=decision,
    )
    if args.write:
        save(HERE / "measurements.json", result)
    elif result != read(HERE / "measurements.json"):
        raise ValueError("Rebuilt live road evidence differs")
    print(result["qualification"])
