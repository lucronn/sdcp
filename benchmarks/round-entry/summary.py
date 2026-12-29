"""Check the frozen entry and play thresholds on the public receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def first_turns(root, plan, role):
    report = read(root / f"{role}-openings.json")
    assert report["notebook"] == plan["books"][role]
    assert report["judge"] == digest(root / "openings.py")
    assert report["games"].keys() == plan["cases"].keys()
    positive = adverse = 0
    breakdown = {}
    for name, family in report["games"].items():
        assert family["sha256"] == digest(root / "prompts" / f"{name}.json")
        for cases in (family["positive"], family["adverse"]):
            assert len(cases) == 4
            for case in cases:
                assert 0 <= case["ms"] < 200
                assert case["matched"] == (case["actual"] == case["expected"])
        assert all(c["expected"] == ["skip", {}] for c in family["adverse"])
        count = sum(c["matched"] for c in family["positive"])
        breakdown[name] = count
        positive += count
        adverse += sum(c["matched"] for c in family["adverse"])
    assert report["totals"] == dict(positive=positive, adverse=adverse)
    passed = positive >= 18 and adverse == 24
    assert report["passed"] == passed
    return dict(correct=positive, by_family=breakdown, adverse_inputs=24 - adverse, passed=passed)


def compare(root, pin):
    lab = root / "fresh"
    assert pin == digest(lab / "registration.json")
    plan = read(lab / "registration.json")
    assert plan["controls"] == digest(lab / "controls.json")
    controls = read(lab / "controls.json")
    assert set(controls["verified"]) == set(plan["cases"]) and len(plan["cases"]) == 6
    assert all(card["score"] > 0 for card in controls["observations"].values())
    results = read(lab / "results.json")
    assert results["registration"] == pin
    assert results["games"].keys() == plan["cases"].keys()
    openings, players = {}, {}
    for role, book in plan["books"].items():
        openings[role] = first_turns(root, plan, role)
        replay = read(lab / f"{role}-replay.json")
        assert replay["registration"] == pin and replay["notebook"] == book
        assert replay["matching_actions"] == replay["calls"] == 894
        assert (replay["verified_pictures"], replay["receipts"]) == (3576, 888)
        durations, active, scored = [], [], []
        for name, game in results["games"].items():
            card = game["players"][role]
            assert card["notebook"] == book and card["seed"] == plan["cases"][name]["seed"]
            assert (card["steps"], card["pictures"], card["receipts"]) == (149, 596, 148)
            assert replay["games"][name]["matching_actions"] == 149
            assert replay["games"][name]["ordered_requests"] == card["ordered_requests"]
            assert 0 <= card["relay_ms"]["maximum"] < 200
            durations.append(card["relay_ms"]["maximum"])
            if card["entry_frame"]:
                active.append(name)
            if card["score"]:
                assert 0 < card["entry_frame"] < card["first_point_frame"]
                assert card["score"] == len(card["events"]) <= 8
                scored.append(name)
        assert scored == results["progress"][role]
        players[role] = dict(entered=active, scored=scored, max_relay_ms=max(durations))
    outcomes = {}
    for role in ("reference", "ranked"):
        tally = dict(won=[], lost=[], tied=[], both_idle=[])
        for name, game in results["games"].items():
            pair = game["comparisons"][f"{role}-trial"]
            assert pair["matched_pictures"] == (pair["first_difference"] or 596)
            other, trial = (game["players"][key] for key in (role, "trial"))
            delta = trial["score"] - other["score"]
            assert pair["winner"] == ("trial" if delta > 0 else role if delta < 0 else "tie")
            if delta:
                tally["won" if delta > 0 else "lost"].append(name)
            else:
                tally["tied"].append(name)
            assert pair["idle_tie"] == (trial["active"] == other["active"] == 0)
            if pair["idle_tie"]:
                tally["both_idle"].append(name)
        outcomes[role] = tally
    versus = outcomes["reference"]
    passed = len(players["trial"]["scored"]) >= 3 and len(versus["won"]) >= 2 and not versus["lost"]
    return dict(registration=pin, players=players, versus=outcomes, openings=openings,
                live_passed=passed, passed=passed and openings["trial"]["passed"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--registration", required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep assertions enabled")
    print(json.dumps(compare(args.root, args.registration), indent=2, allow_nan=False))
