"""Compare the three two-minute races and reproduce each registered life from its own camera."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from original import HERE, HEALTH, digest, read
from register import registered

sys.path.insert(0, str(HEALTH / "right-turn-clearance"))
from paired_lives import compare_attempts
from score import inspect_race


def measure(work, original, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent
    from race_score import read_race_score

    builds = read(HERE / "builds.json")
    labels = read(HERE / "labels.json")
    targets = read(HERE / "choices.json")
    if (
        digest(Path(agent.__file__)) != builds["control"]["agent"]
        or registered(original) != targets
    ):
        raise ValueError("Different player or reference")
    baseline = inspect_race(
        original.parent,
        "trial",
        read(HEALTH / "before-the-descent/builds.json")["trial"],
        labels,
        agent,
        read_race_score,
        road="width05",
        seed=606925,
    )
    if (
        baseline["cards"] != [313, 284]
        or baseline["crash_frames"] != [1108, 2087]
        or not baseline["complete"]
    ):
        raise ValueError("Unexpected original life scores")
    attempts = [
        (group, case, work / group / case)
        for group in ("first", "repeat")
        for case in ("control", *targets)
        if (work / group / case).is_dir()
    ]
    result = compare_attempts(
        original,
        baseline,
        builds,
        labels,
        targets,
        attempts,
        "width05",
        606925,
        agent,
        read_race_score,
    )
    if set(result["selected_attempts"]) != set(builds):
        raise ValueError("Missing a registered case")
    for group, case, _ in attempts:
        if group == "repeat" and result["attempts"]["first-" + case]["complete"]:
            raise ValueError(
                "The registered comparison allows repeating an incomplete race only"
            )
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("work", "original", "player", "kit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = measure(
        args.work.resolve(),
        args.original.resolve(),
        args.player.resolve(),
        args.kit.resolve(),
    )
    if args.check:
        if result != read(HERE / "measurements.json"):
            raise ValueError(
                "The original races disagree with the published measurements"
            )
    else:
        (HERE / "measurements.json").write_text(
            json.dumps(result, indent=2, allow_nan=False) + "\n"
        )
    for case, chosen in result["selected_attempts"].items():
        sample = result["attempts"][chosen]
        print(
            case,
            sample["eligible"],
            sample["cards"],
            sample["final"],
            sample.get("life"),
        )
