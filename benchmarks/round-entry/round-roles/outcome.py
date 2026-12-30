"""Reconcile the frozen wording, agent replies, complete source trajectories and live game results."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json

panel = run_path(str(Path(__file__).with_name("panel.py")))
read, digest, require = (panel[k] for k in ("read", "digest", "require"))


def language(deck, report):
    rows = report["rows"]
    expected = [(a, group, i, line) for a, author in enumerate(deck, 1)
                for group in ("eligible", "adverse") for i, line in enumerate(author[group], 1)]
    require([(r["author"], r["group"], r["index"], r["line"]) for r in rows] == expected, "Changed deck order")
    require(len(report["canonical"]) == len(report["legends"]) == 3, "Expected three gameplay legends")
    matches, active, plans, opened = [], [], [], []
    for row in rows:
        states = row["states"]
        key = f"{row['author']}.{row['index']}"
        require(len(states) == 3, "Missing gameplay condition")
        if row["group"] == "eligible":
            if states == report["canonical"]:
                matches.append(key)
        else:
            if any(s["timing"] is not None for s in states):
                active.append(key)
            if any(s["plan"] is not None for s in states):
                plans.append(key)
            if any(s["action"][0] == "press_key" for s in states):
                opened.append(key)
    totals = dict(valid=16, adverse=16, valid_matching_all_legends=len(matches),
                  adverse_timed_on_any_legend=len(active), adverse_plan_on_any_legend=len(plans),
                  ordinary_opening_on_any_adverse=len(opened))
    require(report["totals"] == totals, "Different language totals")
    return dict(**totals, matching=matches, adverse_timing=active, adverse_plans=plans, ordinary_openings=opened)


def results(folder):
    lock = read(folder / "freeze.json")
    plan = read(folder / "registration.json")
    check = digest(folder / "registration.json")
    require(plan["freeze"] == digest(folder / "freeze.json") and plan["deck"] == digest(folder / "deck.json"),
            "Registration does not match its freeze or deck")
    deck = read(folder / "deck.json")
    comparisons = {}
    inputs = {}
    for role, player in lock["players"].items():
        report = read(folder / f"holdout-{role}.json")
        tests = read(folder / f"replay-{role}.json")
        require(tests["role"] == role and tests["registration"] == check and
                report["player"] == tests["notebook"] == player["notebook"] and
                report["agent"] == player["modules"]["agent.py"] and
                report["input_deck"] == tests["deck"] == plan["deck"], "Changed study identity")
        incoming = {key: report[key] for key in ("original_camera_request", "legends", "canonical")}
        if inputs:
            require(incoming == inputs, "Different original observation or canonical controls")
        inputs = incoming
        counts = language(deck, report)
        require(list(tests["games"]) == lock["trajectory_check"]["games"], "Different familiar recordings")
        keys = [f"{a}.{i}" for a in (1, 2) for i in range(1, 9)]
        for game in tests["games"].values():
            require(set(game["replies"]) == {"control", *keys} and game["replies"]["control"]["matched"] == 299,
                    "Incomplete wording records or changed baseline")
        matches = [key for key in keys if all(game["replies"][key]["matched"] == 299
                                              for game in tests["games"].values())]
        require(matches == tests["matched_both"], "Different complete trajectories")
        comparisons[role] = dict(**counts, matched_both_recordings=matches)
    target = lock["targets"]
    before, after = (comparisons[r]["valid_matching_all_legends"] for r in ("parent", "candidate"))
    passed = (after >= target["language_minimum_positives"]
              and (after > before or not target["language_improvement_over_parent"])
              and comparisons["candidate"]["adverse_timed_on_any_legend"] == target["language_adverse_activations"])
    live = read(folder / "episodes/summary.json")
    require(live["registration"] == check and live["fresh"] == plan["fresh"] == plan["names"] and
            live["players"] == {role: p["notebook"] for role, p in lock["players"].items()},
            "Changed live comparison")
    scores = {}
    for name in plan["names"]:
        game = live["games"][name]
        case = plan["games"][name]
        require(game["order"] == case["order"] and game["seed"] == case["seed"], "Different game inputs")
        for player in game["live"].values():
            require((player["steps"], player["receipts"], player["pictures"]) == (299, 298, 1196),
                    "Missing live evidence")
        points = {r: {s: card["scores"][s]["points"] for s in ("30", "60")} for r, card in game["live"].items()}
        delta = points["candidate"]["60"] - points["parent"]["60"]
        scores[name] = dict(phrase=f"{case['author']}.{case['sentence']}", points=points, difference_at_60=delta)
    wins = sum(s["difference_at_60"] > 0 for s in scores.values())
    losses = sum(s["difference_at_60"] < 0 for s in scores.values())
    games_passed = wins >= target["fresh_minimum_wins"] and losses <= target["fresh_maximum_losses"]
    require(live["fresh_target_met"] == games_passed, "Different game outcome")
    return dict(registration=check, targets=target, language=comparisons, language_target_met=passed,
                scores=scores, fresh_target_met=games_passed, live_totals=live["totals"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    print(json.dumps(results(args.folder), indent=2, allow_nan=False))
