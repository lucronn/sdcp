"""Register, run and independently replay eight one-minute steering pairs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


GAMES = ("parking", "notturn", "rolls", "scaffold", "twhols", "rolfrg", "teeter", "reflector")
ROLES = ("parent", "candidate")
PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
PREVIOUS = "86e5282f8c6654a153d31e2aa9192e21bb47ddb0483d4620a15490e96ed87daf"
SOURCES = {
    "restart-phrases/transfer": "00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1",
    "score-feedback": "262c0dcb2cf89a89f7e2fab6682d3bfe1257b6bef449c4ed5c8324812cafe4c1",
    "one-key": "34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902",
    "named-controls": "7554a7e66a29661e66c38091b63be861186cea79a2b58d1ceecda9dd6dd7959d",
}
SALT = "opening-timing-{comment}"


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
    args.books = dict(parent=args.book50, candidate=args.book52)
    args.pins = dict(parent=PARENT, candidate=args.pin52)
    assert args.pin52 != PARENT and {role: digest(book) for role, book in args.books.items()} == args.pins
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
    assert lock["players"] == args.pins and lock["games"] == list(GAMES)
    assert lock["sources"] == SOURCES and lock["salt"] == SALT
    assert lock["scripts"]["study.py"] == digest(Path(__file__))
    assert args.comment > 0
    salt = SALT.format(comment=args.comment)
    rounds = args.benchmarks / "round-entry"
    panels = {name: read(rounds / name / "registration.json", pin)["games"] for name, pin in SOURCES.items()}
    games = {}
    for index, game in enumerate(GAMES):
        original = next(cases[game] for cases in panels.values() if game in cases)
        registry = original["registry"]
        usual = original.get("usual_controls", registry["controls"])
        assert usual.startswith("Space is the only button. Press Space to start or retry after game over.\n")
        controls = usual.replace(" or retry after game over", "", 1)
        assert controls.split("\n", 1)[1] == usual.split("\n", 1)[1]
        seed = crc32(f"{salt}:{game}".encode())
        assert seed != original["seed"]
        case = {key: original[key] for key in ("game", "date", "source", "group", "viewport")}
        assert case["game"] == game
        order = list(ROLES if index % 2 == 0 else ROLES[::-1])
        games[game] = dict(case, salt=salt, seed=seed, seconds=60, registry=dict(registry, controls=controls),
                           usual_controls=usual, order=order)
    return dict(freeze=freeze, public_comment=args.comment, players=args.pins, names=list(GAMES), games=games)


def summary(args, live, tools, plan, pin):
    read = live["read"]
    totals = Counter(attempts_with_input_errors=0)
    outcomes = dict(wins=0, ties=0, losses=0)
    games = {}
    for game, case in args.cases.items():
        if args.mode == "check":
            for role in case["order"]:
                live["verify"](args, tools, game, role)
        pair = live["summarize_game"](args, tools, game, totals)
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
    assert totals["minutes"] == 16 and totals["steps"] == totals["replayed"] == 4784
    assert totals["receipts"] == 4768 and totals["pictures"] == 19136
    result = dict(registration=pin, freeze=plan["freeze"], players=args.pins,
                  games=games, totals=dict(totals), outcomes=outcomes)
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
    for key in ("benchmarks", "kit", "source", "cache", "book50", "book52"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin52")
    cli.add_argument("comment", type=int)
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
