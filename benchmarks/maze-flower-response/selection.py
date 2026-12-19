"""Apply the score and delivery criteria registered before the flower-response practices."""

from day import score
import json


def selection():
    results = {name: score(name) for name in ("april", "september", "july")}
    april, september, july = (results[d] for d in ("april", "september", "july"))
    scores_hold = (
        april["trial"]["peak"] > 352
        and september["trial"]["peak"] >= 1504
        and july["trial"]["peak"] >= july["selected"]["peak"]
    )
    days = {}
    repeats = []
    for name, pair in results.items():
        selected, trial = pair["selected"], pair["trial"]
        days[name] = dict(
            selected_peak=selected["peak"],
            trial_peak=trial["peak"],
            selected_missing=selected["missing"],
            trial_missing=trial["missing"],
            trial_steps=trial["steps"],
            recorded_choices=len(pair["choices"]),
        )
        if scores_hold and trial["missing"]:
            repeats.append(name)
        if scores_hold and name == "july" and selected["missing"]:
            repeats.append("july-control")
    return dict(
        days=days,
        score_criteria_met=scores_hold,
        required_repeats=repeats,
        cross_game_qualification_eligible=scores_hold
        and not repeats
        and all(r["trial"]["clean"] for r in results.values())
        and july["selected"]["clean"],
    )


if __name__ == "__main__":
    print(json.dumps(selection(), indent=2))
