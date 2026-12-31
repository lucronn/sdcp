"""Pair six one-minute recordings with the original controls and independently written goals."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


SOURCE = "34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902"
STEERING = "bdc7d661833d0c0c07b861658b3badf876f311a1094f6ae1b652a4ce53f6a5f3"
SHORT_PRESS = "67c974d28caa2f6bd4bc14948349a0c79a09be6d79af5f8a559781bffa7d3de8"
GAMES = ("jumpon", "zartan", "forfour", "descents", "teeter", "froooog")
ROLES = ("parent", "candidate")
PARENT = "3d481bc60b7346b86893efe7fe0cc6cc2a48672b37d9093b6f3c8d084257c997"
SALT = "time-budget-{comment}"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def registration(args, read):
    freeze = digest(args.out / "freeze.json")
    lock = read(args.out / "freeze.json", freeze)
    assert lock["scripts"]["study.py"] == digest(Path(__file__))
    assert lock["players"] == args.pins and lock["salt"] == SALT
    assert lock["source"] == SOURCE and lock["games"] == list(GAMES)
    assert type(args.comment) is int and args.comment > 0

    source = read(args.benchmarks / "round-entry/one-key/registration.json", SOURCE)
    assert source["names"] == list(GAMES)
    goals = read(args.out / "challenges.json", lock["challenges"])
    assert isinstance(goals, list) and len(goals) == len(GAMES)
    assert all(isinstance(text, str) and text.strip() for text in goals)
    assert len({text.strip() for text in goals}) == len(GAMES)

    salt = SALT.format(comment=args.comment)
    previous = read(args.benchmarks / "round-entry/scoring-conditions/registration.json",
                    "ea8cf3cf19a250decc1b209414337b514f793d2b103ca8103208e4bf57340138")
    latest = read(args.benchmarks / "round-entry/score-intent/registration.json",
                  "5bba523b8d69d77aa2030b003b32a5fe3611764188f8a67201fb484a1192581b")
    modifiers = read(args.benchmarks / "round-entry/round-modifiers/registration.json",
                     "c4c103321451c5e078f53ab5b46893d88e247a38dcb6bf67b849839af467b857")
    opening = read(args.benchmarks / "round-entry/opening-player/registration.json",
                   "d09ccc92c8b1f80bb864ada33601a9b971339c52f76c836fd487ba49de68a9ea")
    grid = read(args.benchmarks / "round-entry/known-grid/outcome.json", lock["selected"])
    assert grid["notebook"] == PARENT == args.pins["parent"]
    clock = read(args.benchmarks / "round-entry/round-clock/registration.json",
                 "37f5ed5f6e6f2c1ede0b195e4d96708535f319e5a80508faca70c1f39363e268")
    seeds = {case["seed"] for plan in (source, previous, latest, modifiers, opening, clock)
             for case in plan["games"].values()}
    seeds.update(pair["seed"] for pair in grid["pairs"].values())
    games = {}
    for index, name in enumerate(GAMES):
        original = source["games"][name]
        assert original["game"] == name and original["registry"]["description"] != goals[index]
        seed = crc32(f"{salt}:{name}".encode())
        assert seed not in seeds
        seeds.add(seed)
        order = ROLES if index % 2 == 0 else ROLES[::-1]
        registry = dict(original["registry"], description=goals[index])
        games[name] = dict(original, registry=registry, salt=salt, seed=seed, seconds=60, order=list(order))
    return dict(freeze=freeze, public_comment=args.comment, players=args.pins, names=list(GAMES), games=games)


def main(args):
    rounds = args.benchmarks / "round-entry"
    helper = rounds / "short-press/study.py"
    assert digest(helper) == SHORT_PRESS
    load = run_path(str(helper))["load"]
    steering = load(rounds / "steering-return/study.py", STEERING)
    runner = load(rounds / "opening-timing/study.py", steering.RUNNER)
    # The original runner checks the kit, notebooks, registration bytes and capture order.
    runner.PARENT = PARENT
    runner.registration = registration
    runner.summary = steering.summary
    args.book50, args.book52, args.pin52 = args.parent, args.candidate, args.pin
    return runner.main(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "parent", "candidate"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("comment", type=int)
    cli.add_argument("out", type=lambda p: Path(p).resolve())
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
    elif options.game is not None or options.role is not None:
        cli.error("Only record and pack take --game and --role")
    print(json.dumps(main(options), indent=2, allow_nan=False))
