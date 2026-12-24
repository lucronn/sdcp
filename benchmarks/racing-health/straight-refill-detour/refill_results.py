"""Rebuild live participants, scores, eligible clear paths and the registered selection checks."""

from argparse import ArgumentParser
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LAST = HERE.parent / "one-extra-detour-tick"
FULL = HERE.parent / "fractional-car-health"
sys.path.insert(0, str(FULL))
from road_results import action, camera, measure, parsed, qualification, read, save


def witnesses(race):
    import agent

    original = agent.straight_refill_column
    frames = camera(race)
    driver = agent.Agent()
    checked = set()
    eligible = {}
    frame = None

    def recorded(column, start, y, shifts, blocked, healing):
        result = original(column, start, y, shifts, blocked, healing)
        checked.add(frame)
        if result:
            eligible.setdefault(frame, set()).add(column - start)
        return result

    with patch.object(agent, "straight_refill_column", recorded):
        for turn in parsed(race, "turns.jsonl"):
            frame = turn["frame"]
            if action(driver, *frames(frame)) != [turn["tool"], turn["params"]]:
                raise ValueError(
                    f"Live candidate reply differs on {race.name} at {frame}"
                )
    return dict(
        checked_decisions=len(checked),
        refill_columns_by_frame={
            str(t): sorted(offsets) for t, offsets in eligible.items()
        },
    )


def decision(attempts, courses):
    result = qualification(attempts, courses, extra_studies=(FULL, LAST))
    chosen = {n: attempts[group][n] for n, group in result["chosen"].items()}
    target = chosen["corner2"]
    event = target["first_turn"]
    trial = target["trial"]
    result["checks"].update(
        ordinary_right_at_396=bool(
            event
            and event["frame"] == 396
            and event["accepted"]["trial"] == [["ArrowRight"]] * 4
            and 8
            in target["trial_observations"]["refill_columns_by_frame"].get("396", [])
        ),
        clean_target_at_least_665=trial["total"] >= 665 and not trial["crash_frames"],
        previous_loss_reproduced=(
            chosen["extraTick3"]["release"]["total"] == 612
            and len(chosen["extraTick3"]["release"]["crash_frames"]) == 1
        ),
    )
    result["qualifies_for_stock"] = all(result["checks"].values())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("archives", "source", "kit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    data = measure(
        args.archives.resolve(),
        args.source.resolve(),
        args.kit.resolve(),
        study=HERE,
        decision=decision,
        inspect_trial=witnesses,
    )
    if args.write:
        save(HERE / "measurements.json", data)
    elif data != read(HERE / "measurements.json"):
        raise ValueError("The twelve-road comparison differs")
    print(data["qualification"])
