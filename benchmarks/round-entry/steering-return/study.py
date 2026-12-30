"""Register and replay one recovery pair and four fresh two-game cohorts."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from zlib import crc32


RUNNER = "4f6291dfb6130563643fdb0b32fe4ef1b119319fa6f08c8ec41a7d76f64ddd6f"
SOURCE = "622a64aade100e69bfcc2e17a3cfc8220c21a52112762709bbc5e03d16690e72"
SALT = "steering-return-{comment}"
FRESH = ("fresh-1", "fresh-2", "fresh-3", "fresh-4")
GAMES = ("parking", "notturn")
ROLES = ("parent", "candidate")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def registration(args, read):
    path = args.evidence / "freeze.json"
    freeze = digest(path)
    lock = read(path, freeze)
    assert lock["players"] == args.pins and lock["salt"] == SALT
    assert lock["source"] == SOURCE and lock["scripts"]["study.py"] == digest(Path(__file__))
    original = read(args.benchmarks / "round-entry/round-permission/registration.json", SOURCE)["games"]
    if args.cohort == "recovery":
        games = {"notturn": original["notturn"]}
    else:
        games = {}
        salt = f"{SALT.format(comment=args.comment)}:{args.cohort}"
        for index, game in enumerate(GAMES):
            case = original[game].copy()
            del case["instruction"]
            seed = crc32(f"{salt}:{game}".encode())
            assert seed != case["seed"]
            order = ROLES if (FRESH.index(args.cohort) + index) % 2 == 0 else ROLES[::-1]
            registry = dict(case["registry"], controls=case["usual_controls"])
            games[game] = dict(case, salt=salt, seed=seed, registry=registry, order=list(order))
    return dict(freeze=freeze, public_comment=args.comment, players=args.pins, names=list(games), games=games)


def summary(args, live, tools, plan, pin):
    totals = Counter(attempts_with_input_errors=0)
    outcomes = dict(wins=0, ties=0, losses=0)
    positive_to_zero = 0
    games = {}
    for game, case in args.cases.items():
        if args.mode == "check":
            for role in case["order"]:
                live["verify"](args, tools, game, role)
        pair = live["summarize_game"](args, tools, game, totals)
        for role, arm in pair["live"].items():
            path = args.out / "episodes" / game / (role + ".json")
            card = live["read"](path, arm["report"])["recorded"]
            arm["first_action"] = card["first_action"]
            arm["points"] = {cutoff: row["points"] for cutoff, row in card["scores"].items()}
            assert arm["points"].keys() == {"30", "60"}
        parent, candidate = (pair["live"][role]["points"] for role in ROLES)
        delta = {cutoff: candidate[cutoff] - parent[cutoff] for cutoff in parent}
        pair["candidate_minus_parent"] = delta
        outcomes["wins" if delta["60"] > 0 else "losses" if delta["60"] < 0 else "ties"] += 1
        positive_to_zero += int(parent["60"] > 0 and candidate["60"] == 0)
        games[game] = pair
    runs = 2 * len(plan["names"])
    assert totals["minutes"] == runs and totals["steps"] == totals["replayed"] == 299 * runs
    assert totals["receipts"] == 298 * runs and totals["pictures"] == 1196 * runs
    result = dict(registration=pin, freeze=plan["freeze"], players=args.pins, games=games,
                  totals=dict(totals), outcomes=outcomes, positive_to_zero=positive_to_zero)
    path = args.out / "summary.json"
    if args.mode == "check":
        assert live["read"](path) == result, "Regraded comparison differs from the published summary"
    else:
        live["save"](path, result)
    return result


def main(args):
    path = args.benchmarks / "round-entry/opening-timing/study.py"
    assert digest(path) == RUNNER, path
    spec = spec_from_file_location("opening_timing", path)
    runner = module_from_spec(spec)
    spec.loader.exec_module(runner)
    # Keep the pinned setup, registration checks, capture order and independent regrade.
    runner.registration = registration
    runner.summary = summary
    args.book52, args.pin52 = args.book58, args.pin58
    args.out = args.evidence / args.cohort
    return runner.main(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "book50", "book58"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin58")
    cli.add_argument("comment", type=int)
    cli.add_argument("evidence", type=lambda p: Path(p).resolve())
    cli.add_argument("cohort", choices=("recovery", *FRESH))
    cli.add_argument("--game", choices=GAMES)
    cli.add_argument("--role", choices=ROLES)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if options.comment <= 0:
        cli.error("Supply a positive public comment number")
    if options.mode in ("record", "pack"):
        if options.game is None or options.role is None:
            cli.error("Specify --game and --role")
        if options.cohort == "recovery" and options.game != "notturn":
            cli.error("The recovery game is notturn")
    elif options.game is not None or options.role is not None:
        cli.error("Only record and pack take --game and --role")
    print(json.dumps(main(options), indent=2, allow_nan=False))
