"""Reconcile the registered launch, repeat and paired visible-score targets."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json


opening = run_path(str(Path(__file__).with_name("opening.py")))
physical = opening["physical"]
digest, read, require = (opening[k] for k in ("digest", "read", "require"))


def language(report, deck):
    require(report["legends"] == list(opening["language"]["LEGENDS"]), "Wrong play legends")
    expected = [(i, group, j, line) for i, writer in enumerate(deck, 1)
                for group in ("eligible", "adverse") for j, line in enumerate(writer[group], 1)]
    rows = report["rows"]
    require(len(expected) == 32 and expected == [
        (r["author"], r["group"], r["index"], r["line"]) for r in rows], "Changed lines or order")
    correct, first, forbidden, repeated, timing, unsupported = [], [], [], [], [], []
    decisions = reached_end = 0
    for row in rows:
        results = row["results"]
        require(len(results) == 3, "Missing gameplay legend")
        label = f"{row['group']}-{row['author']}.{row['index']}"
        for item in results:
            count = item["decisions"]
            press = physical(item["first"])
            track = {0: "r389", 100: "once"}.get(press)
            require(track == item["track"] and 1 <= count <= 299, "Wrong follow-up history")
            decisions += count
            if track is None:
                require(count == 1 and item["later"] is None, "Continued an unsupported first move")
                unsupported.append(label)
            elif item["later"] is not None:
                require(count >= 2 and item["later"]["frame"] == 4 * count
                        and physical(item["later"]["action"]) != 0, "Bad divergence")
            else:
                require(count == 299, "Incomplete history")
                reached_end += 1
        if any(r["timed"] for r in results):
            timing.append(label)
        if any(r["track"] == "once" and r["later"] for r in results):
            repeated.append(label)
        if row["group"] == "eligible":
            if all(r["track"] == "once" for r in results):
                first.append(label)
                if all(not r["timed"] and r["later"] is None for r in results):
                    correct.append(label)
        elif any(physical(r["first"]) != 0 or r["later"] is not None for r in results):
            forbidden.append(label)
    return dict(clear=16, adverse=16, first_press=len(first), first_press_lines=first,
                correct_single_openings=len(correct), correct_lines=correct,
                forbidden_openings=len(forbidden), forbidden_lines=forbidden,
                repeated_presses=len(repeated), repeated_lines=repeated, timed_lines=timing,
                unsupported_first=sorted(set(unsupported)), decisions=decisions,
                complete_histories=reached_end)


def outcomes(folder):
    plan = read(folder / "registration.json")
    lock = read(folder / "freeze.json")
    pin = digest(folder / "registration.json")
    require(digest(folder / "freeze.json") == plan["freeze"] and digest(folder / "deck.json") == plan["deck"],
            "Wrong registration")
    deck = read(folder / "deck.json")
    tests = {}
    probe = read(folder / "probe.json")
    require(probe["player"] == lock["players"]["candidate"]["notebook"], "Different probe player")
    for role, player in lock["players"].items():
        report = read(folder / f"openings-{role}.json")
        require(report["role"] == role and report["player"] == player["notebook"]
                and report["registration"] == pin and report["deck"] == plan["deck"]
                and report["camera"] == probe["camera"], "Changed comparison inputs")
        tests[role] = language(report, deck)
    target = lock["targets"]
    before, after = (tests[role]["correct_single_openings"] for role in ("parent", "candidate"))
    trial = tests["candidate"]
    passed = (after >= target["opening_minimum_positives"]
              and (after > before or not target["opening_improvement_over_parent"])
              and trial["forbidden_openings"] == target["forbidden_openings"]
              and trial["repeated_presses"] == target["repeated_presses"]
              and not trial["unsupported_first"] and not trial["timed_lines"])
    live = read(folder / "episodes/summary.json")
    require(live["registration"] == pin and live["fresh"] == plan["names"] == plan["fresh"]
            and live["players"] == {k: p["notebook"] for k, p in lock["players"].items()},
            "Wrong live players or games")
    scores, differences = {}, []
    for name in plan["names"]:
        game, case = live["games"][name], plan["games"][name]
        require(game["order"] == case["order"] and game["seed"] == case["seed"], "Changed inputs")
        cards = {}
        for role, record in game["live"].items():
            require((record["steps"], record["receipts"], record["pictures"]) == (299, 298, 1196),
                    "Missing live evidence")
            scores_by_time = {s: record["scores"][s]["points"] for s in ("30", "60")}
            cards[role] = dict(first_frame=record["first_action"], calls=record["calls"],
                               distinct_pictures=record["distinct"], points=scores_by_time)
        delta = cards["candidate"]["points"]["60"] - cards["parent"]["points"]["60"]
        differences.append(delta)
        scores[name] = dict(phrase=f"{case['author']}.{case['sentence']}", players=cards, difference_at_60=delta)
    wins, losses = sum(d > 0 for d in differences), sum(d < 0 for d in differences)
    fresh = wins >= target["fresh_minimum_wins"] and losses <= target["fresh_maximum_losses"]
    require(fresh == live["fresh_target_met"], "Changed score verdict")
    return dict(registration=pin, targets=target, opening=tests, opening_target_met=passed,
                scores=scores, fresh_target_met=fresh, totals=live["totals"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    print(json.dumps(outcomes(cli.parse_args().folder), indent=2, allow_nan=False))
