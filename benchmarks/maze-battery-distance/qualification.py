"""Apply the battery-distance notebook's registered score and delivery criteria."""

import json

from course import DATES, HERE, read_game


def check():
    ids = json.loads((HERE / "identity.json").read_bytes())
    dates = {}
    for name, day in DATES.items():
        selected = (
            HERE.parent / "maze-flower-response/july-control"
            if name == "july"
            else HERE.parent / "maze-next-floor" / (name + "-control-repeat")
        )
        control, _ = read_game(selected, day, ids["selected"], ids["selected_agent"])
        trial, _ = read_game(HERE / name, day, ids["candidate"], ids["candidate_agent"])
        threshold = {"april": 353, "september": 1504, "july": control["peak"]}[name]
        dates[name] = dict(
            selected_peak=control["peak"],
            trial_peak=trial["peak"],
            minimum_peak=threshold,
            score_met=trial["peak"] >= threshold,
            delivered=trial["steps"],
            missing=trial["missing"],
            errors=trial["errors"],
            clean=trial["clean"],
        )
    scores_met = all(r["score_met"] for r in dates.values())
    return dict(
        days=dates,
        score_criteria_met=scores_met,
        repeats_required=[
            name for name, row in dates.items() if scores_met and row["missing"]
        ],
        eligible_for_four_game_qualification=scores_met
        and all(r["clean"] for r in dates.values()),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
