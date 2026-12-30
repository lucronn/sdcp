"""Register, run and independently replay six one-minute pairs with new round instructions."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


GAMES = ("divarr", "twhols", "parking", "rolls", "rwheel", "notturn")
ROLES = ("parent", "candidate")
PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
HEADS = "90c3acbb8762de3de62b5c1a7532ad53e3a16155eddbb19ee79292f11e3a8c0b"
PREVIOUS = "86e5282f8c6654a153d31e2aa9192e21bb47ddb0483d4620a15490e96ed87daf"
REGISTRATION = "00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1"
SUMMARY = "4e76b012c948bf884642410923fbfb42f6f0516bd2c56cff60fed5beec2522d2"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def setup(args):
    """Reuse the pinned organizer and scorer without the preceding study's single-game draw."""
    rounds = args.benchmarks / "round-entry"
    previous = rounds / "monochrome/study.py"
    assert digest(previous) == PREVIOUS
    study = run_path(str(previous))
    controls, shared = rounds / "named-controls", rounds / "one-key"
    for name, pin in study["HELPERS"].items():
        assert digest(controls / name) == pin, name
    live = run_path(str(controls / "live.py"))
    clock = live["read"](shared / "freeze.json", study["RUNTIME"])
    for folder, pins in ((args.benchmarks, clock["readers"]), (shared, clock["scorer"])):
        for name, pin in pins.items():
            assert digest(folder / name) == pin, name
    circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    assert circuit["sdk"](args.kit) == clock["sdk"]
    assert digest(args.source / "practice_notebook.py") == clock["practice"]
    assert digest(args.cache / "bundle.js") == clock["bundle"]
    args.books = dict(parent=args.book50, candidate=args.book51)
    args.pins = dict(parent=PARENT, candidate=args.pin51)
    assert args.pin51 != PARENT and {role: digest(book) for role, book in args.books.items()} == args.pins
    sys.path.insert(0, str(shared))
    import panel
    from regrade import Judge

    assert sha256(panel.PAGE.encode()).hexdigest() == clock["page"]
    args.originals = panel
    args.judge = Judge(args.benchmarks, args.kit, args.cache)
    return live


def registration(args, read):
    path = args.out / "freeze.json"
    freeze = digest(path)
    lock = read(path, freeze)
    assert lock["players"] == args.pins and lock["heads"] == HEADS, "Different frozen players or instructions"
    heads = read(args.out / "heads.json", HEADS)
    assert isinstance(heads, list) and len(heads) == 12
    assert all(isinstance(line, str) and line.strip() for line in heads)
    prior = read(args.benchmarks / "round-entry/restart-phrases/transfer/registration.json", REGISTRATION)
    fields = ("game", "date", "salt", "seed", "seconds", "source", "group", "viewport")
    games = {}
    for index, game in enumerate(GAMES):
        original = prior["games"][game]
        assert original["game"] == game and original["seconds"] == 60
        usual = original["usual_controls"]
        _, legend = usual.split("\n", 1)
        controls = "Space is the only button. " + heads[index] + "\n" + legend
        registry = dict(original["registry"], controls=controls)
        case = {key: original[key] for key in fields}
        order = list(ROLES if index % 2 == 0 else ROLES[::-1])
        games[game] = dict(case, registry=registry, usual_controls=usual, heading_number=index + 1, order=order)
    return dict(freeze=freeze, study=digest(Path(__file__)), heads=HEADS, players=args.pins,
                original_registration=REGISTRATION, names=list(GAMES), games=games)


def summary(args, live, tools, plan, pin):
    read = live["read"]
    previous = read(args.benchmarks / "round-entry/restart-phrases/transfer/summary.json", SUMMARY)
    assert previous["registration"] == REGISTRATION
    totals = Counter(attempts_with_input_errors=0)
    outcomes = dict(wins=0, ties=0, losses=0)
    games = {}
    for game, case in args.cases.items():
        if args.mode == "check":
            for role in case["order"]:
                live["verify"](args, tools, game, role)
        pair = live["summarize_game"](args, tools, game, totals)
        pair["original_points"] = {
            cutoff: row["points"][game]["usual"] for cutoff, row in previous["checkpoints"].items()
        }
        for role, arm in pair["live"].items():
            path = args.out / "episodes" / game / (role + ".json")
            card = read(path, arm["report"])["recorded"]
            arm["first_action"] = card["first_action"]
            arm["points"] = {cutoff: row["points"] for cutoff, row in card["scores"].items()}
            assert arm["points"].keys() == {"30", "60"}
        parent, candidate = (pair["live"][role]["points"] for role in ROLES)
        delta = {cutoff: candidate[cutoff] - parent[cutoff] for cutoff in parent}
        pair["candidate_minus_parent"] = delta
        if delta["60"] > 0:
            outcomes["wins"] += 1
        elif delta["60"] < 0:
            outcomes["losses"] += 1
        else:
            outcomes["ties"] += 1
        games[game] = pair
    assert totals["minutes"] == 12 and totals["steps"] == totals["replayed"] == 3588
    assert totals["receipts"] == 3576 and totals["pictures"] == 14352
    result = dict(registration=pin, freeze=plan["freeze"], heads=HEADS, players=args.pins,
                  original_summary=SUMMARY, games=games, totals=dict(totals), outcomes=outcomes)
    path = args.out / "summary.json"
    if args.mode == "check":
        assert read(path) == result, "Regraded comparison differs from the published summary"
    else:
        live["save"](path, result)
    return result


def main(args):
    live = setup(args)
    plan = registration(args, live["read"])
    path = args.out / "registration.json"
    if args.mode == "register":
        return dict(registration=live["save"](path, plan), names=plan["names"])
    pin = sha256((json.dumps(plan, indent=2, allow_nan=False) + "\n").encode()).hexdigest()
    assert live["read"](path, pin) == plan, "Changed registration"
    args.cases = plan["games"]
    if args.mode == "record":
        first, second = args.cases[args.game]["order"]
        if args.role == second:
            assert (args.out / "scratch" / args.game / first / "valid.json").is_file(), "Record first arm first"
        return live["capture"]["capture"](args)
    tools = live["helpers"](args)
    if args.mode == "pack":
        return live["verify"](args, tools, args.game, args.role)
    return summary(args, live, tools, plan, pin)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "book50", "book51"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin51")
    cli.add_argument("out", type=lambda p: Path(p).resolve())
    cli.add_argument("--game", choices=GAMES)
    cli.add_argument("--role", choices=ROLES)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if options.mode in ("record", "pack"):
        if options.game is None or options.role is None:
            cli.error("Specify --game and --role")
    elif options.game is not None or options.role is not None:
        cli.error("Only record and pack take --game and --role")
    print(json.dumps(main(options), indent=2, allow_nan=False))
