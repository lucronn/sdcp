"""Replay four familiar NOTTURN boards and register three fresh two-game comparisons."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


PREVIOUS = "bdc7d661833d0c0c07b861658b3badf876f311a1094f6ae1b652a4ce53f6a5f3"
SOURCE = "37388b9bf120ff15efe08f2adc06cc691a6292757b1a16c5bf66aae50c83d4fa"
SALT = "visible-turns-{comment}"
KNOWN = ("known-1", "known-2", "known-3", "known-4")
FRESH = ("fresh-1", "fresh-2", "fresh-3")
GAMES = ("parking", "notturn")
ROLES = ("parent", "candidate")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def history(args, read):
    """Follow the published outcome through each summary to the original controls and seed."""
    root = args.benchmarks / "round-entry/steering-return"
    outcome = read(root / "outcome.json", SOURCE)
    boards = {}
    for index, name in enumerate(KNOWN, 1):
        cohort = f"fresh-{index}"
        summary = read(root / cohort / "summary.json", outcome["summaries"][cohort])
        plan = read(root / cohort / "registration.json", summary["registration"])
        assert plan["players"] == summary["players"] and plan["players"]["parent"] == args.pins["parent"]
        boards[name] = (plan["games"], summary["games"]["notturn"])
    return boards


def archived(args, read):
    cases, prior = history(args, read)[args.cohort]
    assert cases["notturn"]["seed"] == prior["seed"]
    return dict(r50=prior["live"]["parent"]["points"], r58=prior["live"]["candidate"]["points"])


def registration(args, read):
    path = args.evidence / "freeze.json"
    freeze = digest(path)
    lock = read(path, freeze)
    assert lock["players"] == args.pins and lock["salt"] == SALT and args.comment > 0
    assert lock["source"] == SOURCE and lock["scripts"]["study.py"] == digest(Path(__file__))
    boards = history(args, read)
    if args.cohort in KNOWN:
        cases, _ = boards[args.cohort]
        games = dict(notturn=dict(cases["notturn"], order=["candidate"]))
    else:
        template, _ = boards["known-1"]
        used = {case["seed"] for cases, _ in boards.values() for case in cases.values()}
        salt = f"{SALT.format(comment=args.comment)}:{args.cohort}"
        games = {}
        for index, game in enumerate(GAMES):
            seed = crc32(f"{salt}:{game}".encode())
            assert seed not in used
            used.add(seed)
            order = ROLES if (FRESH.index(args.cohort) + index) % 2 == 0 else ROLES[::-1]
            games[game] = dict(template[game], salt=salt, seed=seed, order=list(order))
    return dict(freeze=freeze, public_comment=args.comment, players=args.pins, names=list(games), games=games)


def known_summary(args, live, tools, plan, pin):
    case = args.cases["notturn"]
    result = live["verify"](args, tools, "notturn", "candidate")
    card, replay, invalid = result["recorded"], result["replay"], result["invalid"]
    assert card["steps"] == replay["matching"] == 299 and card["seed"] == case["seed"]
    assert card["receipts"] == 298 and card["pictures"] == 1196
    errors = 0
    for number, failure in enumerate(invalid, 1):
        assert failure["attempt"] == number and failure["role"] == "candidate"
        clock = failure.get("clock", {})
        errors += int(any(clock.get(k) for k in ("agent_errors", "refused", "dropped")))
    totals = dict(attempts_with_input_errors=errors, steps=card["steps"], receipts=card["receipts"],
                  pictures=card["pictures"], replayed=replay["matching"], minutes=1, invalid_attempts=len(invalid))
    points = {cutoff: score["points"] for cutoff, score in card["scores"].items()}
    assert points.keys() == {"30", "60"}
    report = args.out / "episodes/notturn/candidate.json"
    arm = dict(report=digest(report), archive=result["archive"], invalid=invalid, steps=card["steps"],
               receipts=card["receipts"], calls=card["calls"], relay_ms=card["relay_ms"],
               points=points, first_action=card["first_action"])
    row = dict(group=case["group"], seconds=case["seconds"], seed=case["seed"], order=case["order"],
               live=dict(candidate=arm), archived=archived(args, live["read"]))
    summary = dict(registration=pin, freeze=plan["freeze"], players=args.pins, games=dict(notturn=row), totals=totals)
    path = args.out / "summary.json"
    if args.mode == "check":
        assert live["read"](path) == summary, "Regraded board differs from the published summary"
    else:
        live["save"](path, summary)
    return summary


def main(args):
    rounds = args.benchmarks / "round-entry"
    previous = rounds / "steering-return/study.py"
    assert digest(previous) == PREVIOUS
    steering = run_path(str(previous))
    runner = rounds / "opening-timing/study.py"
    assert digest(runner) == steering["RUNNER"]
    args.book52, args.pin52 = args.book59, args.pin59
    args.out = args.evidence / args.cohort
    live = run_path(str(runner))["setup"](args)
    plan = registration(args, live["read"])
    path = args.out / "registration.json"
    if args.mode == "register":
        return dict(registration=live["save"](path, plan), names=plan["names"])
    pin = sha256((json.dumps(plan, indent=2, allow_nan=False) + "\n").encode()).hexdigest()
    assert live["read"](path, pin) == plan, "Changed registration"
    args.cases = plan["games"]
    if args.mode == "record":
        order = args.cases[args.game]["order"]
        if order.index(args.role) > 0:
            assert (args.out / "scratch" / args.game / order[0] / "valid.json").is_file(), "Record first arm first"
        return live["capture"]["capture"](args)
    tools = live["helpers"](args)
    if args.mode == "pack":
        assert args.role in args.cases[args.game]["order"]
        return live["verify"](args, tools, args.game, args.role)
    summarize = known_summary if args.cohort in KNOWN else steering["summary"]
    return summarize(args, live, tools, plan, pin)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "book50", "book59"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin59")
    cli.add_argument("comment", type=int)
    cli.add_argument("evidence", type=lambda p: Path(p).resolve())
    cli.add_argument("cohort", choices=(*KNOWN, *FRESH))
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
        if options.cohort in KNOWN and (options.game, options.role) != ("notturn", "candidate"):
            cli.error("Known boards take --game notturn --role candidate")
    elif options.game is not None or options.role is not None:
        cli.error("Only record and pack take --game and --role")
    print(json.dumps(main(options), indent=2, allow_nan=False))
