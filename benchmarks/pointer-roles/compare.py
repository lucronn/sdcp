"""Grade both pointer pairs from the recorded pictures and organizer receipts."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path


driver = run_path(str(Path(__file__).with_name("play.py")))
digest = driver["digest"]
PROTOCOL = "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6"


def decision(plan, games, matching):
    roles = plan["notebooks"]
    assert games.keys() == matching.keys() == plan["cases"].keys()
    improved = []
    for name, pair in games.items():
        assert pair.keys() == roles.keys()
        case = plan["cases"][name]
        for role, card in pair.items():
            assert card["notebook"] == roles[role] and card["seed"] == case["seed"]
            assert (card["steps"], card["pictures"], card["receipts"]) == (149, 596, 148)
            outcome = card["outcome"]
            assert outcome["target"] == case["target"]
            assert outcome["count"] == len(outcome["events"])
            assert card["target_met"] == (outcome["count"] >= case["target"])
        match = matching[name]
        through = match["first_different_action"] or pair["parent"]["pictures"]
        assert match["matched_through_change"] == (match["matching_prefix"] >= through)
        if pair["trial"]["outcome"]["count"] > pair["parent"]["outcome"]["count"]:
            improved.append(name)
    for role in roles:
        assert len({pair[role]["agent"] for pair in games.values()}) == 1
    totals = {k: sum(card[k] for pair in games.values() for card in pair.values())
              for k in ("steps", "pictures", "receipts")}
    assert totals == dict(steps=596, pictures=2384, receipts=592)
    achieved = {role: sum(pair[role]["target_met"] for pair in games.values()) for role in roles}
    equal = all(match["matched_through_change"] for match in matching.values())
    return dict(achieved=achieved, improved=improved, totals=totals,
                passed=equal and achieved["trial"] == 2 and len(improved) == 2)


def checked(lab, benchmarks):
    plan = driver["check"](lab, benchmarks)
    score = driver["read"](lab / "comparison.json")
    assert digest(lab / "browser-freeze.json") == score["freeze_sha256"]
    assert score["grader"] == plan["judge"] and score["original_grader"] == plan["grader"]
    assert score["protocol"] == PROTOCOL
    result = decision(plan, score["games"], score["matching"])
    assert all(score[k] == v for k, v in result.items())
    return plan, score


def measure(lab, benchmarks, kit, plan):
    assert digest(kit / "gga/protocol.py") == PROTOCOL
    source = benchmarks / "rewritten-controls/compare.py"
    assert digest(source) == plan["grader"]
    referee = run_path(str(source))
    tools = referee["readers"](benchmarks, kit)
    pair = driver["previous"](benchmarks, "compare.py")["pair"]
    games, matching = {}, {}
    for name in plan["cases"]:
        games[name], matching[name] = pair(lab, plan, name, tools, referee["verify"])
    return dict(games=games, matching=matching, **decision(plan, games, matching),
                freeze_sha256=digest(lab / "browser-freeze.json"), grader=plan["judge"],
                original_grader=plan["grader"], protocol=PROTOCOL)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if not __debug__:
        cli.error("The camera checks require assertions")
    plan = driver["check"](args.lab, args.benchmarks)
    result = measure(args.lab, args.benchmarks, args.kit, plan)
    driver["save"](args.output, result)
    print(result["totals"], result["achieved"], result["improved"])
    raise SystemExit(0 if result["passed"] else 1)
