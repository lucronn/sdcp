"""Offline control: hide one observed upstream obstacle and repeat the frozen route search."""

import argparse
import json
from pathlib import Path
import sys

from contact_replay import evaluate

HERE = Path(__file__).resolve().parent


def controls(root, runtime, sdk):
    sys.path[:0] = [str(runtime), str(sdk)]
    import agent

    trial = json.loads((HERE / "archived-trial.json").read_bytes())
    inspected = {r["frame"] for r in trial["altered"]}
    results = []
    tested = 0
    eligible = set()
    route = agent.track_course

    def compare(line, hazards, blue, car, obs, *args, **prices):
        nonlocal tested
        planned = route(line, hazards, blue, car, obs, *args, **prices)
        if not planned:
            return planned
        for box in agent.road_marks(hazards):
            if box[3] >= car[1] - 24:
                continue
            tested += 1
            eligible.add(obs.frame)
            cropped = hazards.copy()
            cropped.paste(0, box)
            changed = route(line, cropped, blue, car, obs, *args, **prices)
            if tuple(changed) != tuple(planned):
                results.append(
                    {
                        "frame": obs.frame,
                        "picture_box": list(box),
                        "recorded_plan": list(planned),
                        "without_obstacle": list(changed),
                    }
                )
        return planned

    agent.track_course = compare
    try:
        baseline = evaluate(root, runtime, sdk)
        assert baseline == json.loads((HERE / "archived-installed.json").read_bytes())
    finally:
        agent.track_course = route
    return {
        "original_decisions": baseline["matched"],
        "eligible_pictures": len(eligible),
        "individual_obstacles_hidden": tested,
        "pictures_with_changed_steering": len({r["frame"] for r in results}),
        "changed_on_contact_pictures": [r for r in results if r["frame"] in inspected],
        "changed_plans": results,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "runtime", "sdk"):
        p.add_argument(arg, type=lambda v: Path(v).resolve())
    print(json.dumps(controls(**vars(p.parse_args())), indent=2))
