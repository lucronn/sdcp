"""Verify paired camera deliveries and count outcomes with the original four judges."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path


driver = run_path(str(Path(__file__).with_name("play.py")))
digest = driver["digest"]
PROTOCOL = "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6"


def pair(lab, plan, name, tools, verify):
    case = plan["cases"][name]
    cards, pictures, commands = {}, {}, {}
    for role, notebook in plan["notebooks"].items():
        folder = lab / "pairs" / f"{name}-{role}"
        cards[role], pictures[role], commands[role] = verify(
            folder, name, case, notebook, plan["digits"], tools)
    left, right = cards["parent"], cards["trial"]
    assert all(left[key] == right[key] for key in ("first", "steps", "seed", "browser")), name
    moves = zip(commands["parent"], commands["trial"], strict=True)
    change = next((4 * i for i, (a, b) in enumerate(moves, 1) if a != b), None)
    photos = zip(pictures["parent"], pictures["trial"], strict=True)
    prefix = next((i for i, (a, b) in enumerate(photos) if a != b), left["pictures"])
    assert prefix >= 4, f"Opening camera mismatch in {name}"
    matching = dict(first_different_action=change, matching_prefix=prefix,
                    matched_through_change=prefix >= (change or left["pictures"]))
    print(name, left["outcome"]["count"], right["outcome"]["count"], flush=True)
    return cards, matching


def decision(games):
    assert games.keys() == set(driver["GAMES"])
    roles = driver["ROLES"]
    for role in roles:
        assert len({cards[role]["agent"] for cards in games.values()}) == 1
    totals = {k: sum(card[k] for cards in games.values() for card in cards.values())
              for k in ("steps", "pictures", "receipts")}
    assert totals == dict(steps=1342, pictures=5368, receipts=1334)
    achieved = {role: sum(cards[role]["target_met"] for cards in games.values()) for role in roles}
    improved = [name for name, cards in games.items()
                if cards["trial"]["outcome"]["count"] > cards["parent"]["outcome"]["count"]]
    return dict(achieved=achieved, improved=improved, totals=totals,
                passed=achieved["trial"] == 4 and len(improved) >= 2)


def measure(lab, benchmarks, kit, plan):
    assert digest(kit / "gga/protocol.py") == PROTOCOL
    source = benchmarks / "rewritten-controls/compare.py"
    assert digest(source) == driver["GRADER"]
    judge = run_path(str(source))
    tools = judge["readers"](benchmarks, kit)
    # The original memory judge compares the goal with a module constant.
    # Its controls check already uses the registered packet from this run.
    memory = tools["memory"]
    original = memory.GOAL
    try:
        memory.GOAL = plan["cases"]["memory"]["description"]
        games, matching = {}, {}
        for name in plan["cases"]:
            games[name], matching[name] = pair(lab, plan, name, tools, judge["verify"])
    finally:
        memory.GOAL = original
    return dict(games=games, matching=matching, **decision(games))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if not __debug__:
        cli.error("The public camera readers require assertions")
    plan = driver["check"](args.lab, args.benchmarks)
    result = measure(args.lab, args.benchmarks, args.kit, plan)
    result.update(freeze_sha256=digest(args.lab / "browser-freeze.json"), grader=digest(Path(__file__)),
                  protocol=PROTOCOL, original_grader=driver["GRADER"])
    driver["save"](args.output, result)
    print(result["totals"], result["achieved"], result["improved"])
    raise SystemExit(0 if result["passed"] else 1)
