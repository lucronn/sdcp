"""Measure how often the new check would change an earlier recorded reply."""
import sys

from check_cycle import HERE, check_kit, inspect, load_case, observe, read, replay_camera, run


def audit(cache, installed, kit):
    check_kit(kit)
    selected = HERE.parent / "harvest-step"
    plan = read(selected / "series.json")
    index = read(selected / "series-archives.json")
    cards = read(selected / "series-results.json")["boards"]
    trial = read(HERE / "package.json")
    reports = {}
    for day in plan["days"]:
        rows, _, card, source, camera = load_case(day, "trial", plan, index, cache, study=selected)
        assert card == cards[day]["trial"] and source["source"] == trial["parent"]
        report = replay_camera(installed, kit, cache, camera, index, rows, trial, monitor=observe)
        change = report["first_change"]
        if change:
            event, = report["decisions"]
            assert (event["frame"], event["proposed"], event["chosen"]) == (
                change["frame"], change["current"][1]["key"], change["trial"][1]["key"])
            report["decisions"] = [inspect(rows, event)]
        else:
            assert report["matched"] == card["replies"] == 1199 and not report["decisions"]
        reports[day] = report
        print(day, report["matched"], change, file=sys.stderr, flush=True)
    return reports


if __name__ == "__main__":
    run(audit)
