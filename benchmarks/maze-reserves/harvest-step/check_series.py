"""Check every earlier departure and score both notebooks on the four registered dates."""
import json

from trace_departure import HERE, observe, read
from verify_departure import compare_progress, summary, verify_walk
from fresh import compare_pair, measure_boards, run_series
from series import same_picture_choice


def first_attempt(rows):
    end = next((i for i, row in enumerate(rows) if row["key"] == "r"), len(rows))
    return rows[:end]


def compare(selected, trial, events):
    pair = compare_pair(selected, trial, events)
    left, right = selected[0], trial[0]
    steps = [verify_walk(event, right) for event in events]
    if steps:
        assert pair["first_change"]["frame"] == steps[0]["issued"]
        assert pair["first_change"]["selected"] == ("skip", {})
        assert len({step["issued"] for step in steps}) == len(steps)
    earlier = first_attempt(left)
    later = first_attempt(right)
    a, b = summary(earlier), summary(later)
    times = b["first_floor_frames"]
    seconds = {floor: (frame - times[floor]) / 20 for floor, frame in a["first_floor_frames"].items()
               if floor in times}
    return dict(pair, departures=steps, confirmed=sum(step["confirmed"] for step in steps),
                same_picture_choice=same_picture_choice(left, right),
                progress=compare_progress(left, right, steps),
                first_attempt=dict(selected=a, trial=b, seconds_ahead_at_entry=seconds))


def results(cache, plan, index, replays):
    assert list(plan["days"]) == ["dec03", "dec04", "dec05", "dec06"]
    report = measure_boards(cache, plan, index, replays, HERE, compare)
    coverage = report["coverage"]
    boards = report["boards"].values()
    coverage["departures"] = sum(len(board["departures"]) for board in boards)
    coverage["confirmed"] = sum(board["confirmed"] for board in boards)
    report["checks"]["all_steps"] = coverage["confirmed"] == coverage["departures"] > 0
    report["advance"] = all(report["checks"].values())
    return report


if __name__ == "__main__":
    print(json.dumps(run_series(__file__, HERE, observe, results), indent=2))
