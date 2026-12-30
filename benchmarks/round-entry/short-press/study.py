"""Register and replay six one-minute pairs using revision 50's instruction results."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from zlib import crc32

ROUND_CLAUSES = "11a2e7c7295769a09e6d007eabfab0ebcb8190e1d1da52403d002aa1753a7ebd"
GRADER = "dca3c5125371c24fc56aeda7fb39b1e1c9b01fa547205411577ed583004614de"
PREVIOUS_HEADS = "6b1e07556505a5a44583ac9c515b8191ed82c370f2b6771d56f7d9bbe4bf6ca0"
PREVIOUS_DRAW = "75f095278d4a9c8f730d887fcd542a94ecfb08d0be8fe9f17af0c658915904a6"


def load(path, pin):
    assert sha256(path.read_bytes()).hexdigest() == pin, path
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def choose(examples, results):
    # The grader emits the mixed deck first. Match every row in grader order
    # before putting the headings first for the draw.
    by_suite = {"practice": [], "mixed": []}
    assert len(results) == 48
    for example, row in zip(examples, results, strict=True):
        suite, number, text, policy = example
        assert type(row["id"]) is type(number)
        assert (row["suite"], row["id"], row["expected"]) == (suite, number, policy)
        forms = row["decisions"]
        assert set(forms) == {"labelled", "written"}
        for group in forms.values():
            assert isinstance(group, list) and len(group) == 3
        replies = forms["labelled"] + forms["written"]
        assert row["matched"] is (replies == [policy] * 6)
        if policy == "retry":
            by_suite[suite].append(((suite, number, text), replies))

    lines = by_suite["practice"] + by_suite["mixed"]
    assert len(lines) == 24
    skipped = [line for line, replies in lines if replies == ["skip"] * 6]
    supported = [line for line, replies in lines if replies == ["retry"] * 6]
    selected = skipped[:2] + supported[:2]
    unused = [line for line, _ in lines if line not in selected]
    return selected + unused[: 4 - len(selected)]


def registration(args, study, read):
    rounds = args.benchmarks / "round-entry"
    lock = read(args.out / "freeze.json")
    script = study.digest(Path(__file__))
    assert lock["scripts"]["study.py"] == script, "Changed short-press study"
    study.HEADS = lock["heads"]
    plan = study.registration(args, read)
    assert read(args.out / "freeze.json", plan["freeze"]) == lock

    grader = load(rounds / "round-clauses/blind.py", GRADER)
    grader.MIXED, grader.HEADS = lock["deck"], lock["heads"]
    path = args.out / "held-parent.json"
    held_parent = study.digest(path)
    parent = read(path, held_parent)
    assert parent["notebook"] == study.PARENT == lock["players"]["parent"]
    assert (parent["deck"], parent["heads"]) == (grader.MIXED, grader.HEADS)
    assert parent["reference"] == grader.HISTORICAL
    reference = read(rounds / "monochrome/words.json", grader.HISTORICAL)
    assert parent["camera"] == reference["camera"]
    lines = choose(grader.examples(args.out), parent["results"])

    previous = rounds / "repeated-controls"
    heads = read(previous / "heads.json", PREVIOUS_HEADS)
    prior = read(previous / "registration.json", PREVIOUS_DRAW)
    lines.extend(("repeated-controls", number, heads[number - 1]) for number in (5, 6))
    plan.update(
        study=script,
        public_comment=args.comment,
        deck=grader.MIXED,
        held_parent=held_parent,
        previous_heads=PREVIOUS_HEADS,
    )
    salt = f"short-press-{args.comment}"
    for game, (suite, number, text) in zip(plan["names"], lines, strict=True):
        case = plan["games"][game]
        del case["heading_number"]
        case["instruction"] = dict(suite=suite, id=number)
        _, legend = case["usual_controls"].split("\n", 1)
        controls = f"Space is the only button. {text}\n{legend}"
        case["registry"]["controls"] = controls
        old = prior["games"][game]
        if suite == "repeated-controls":
            assert controls == old["registry"]["controls"]
        seed = crc32(f"{salt}:{game}".encode())
        assert seed not in (case["seed"], old["seed"]), "Reused board"
        case.update(salt=salt, seed=seed)
    return plan


def main(args):
    study = load(args.benchmarks / "round-entry/round-clauses/study.py", ROUND_CLAUSES)
    # The pinned study calls its challenger book51.
    args.book51, args.pin51 = args.book56, args.pin56
    live = study.setup(args)
    plan = registration(args, study, live["read"])
    path = args.out / "registration.json"
    if args.mode == "register":
        return {"registration": live["save"](path, plan), "names": plan["names"]}
    pin = sha256(
        (json.dumps(plan, indent=2, allow_nan=False) + "\n").encode()
    ).hexdigest()
    assert live["read"](path, pin) == plan, "Changed registration"
    args.cases = plan["games"]
    if args.mode == "record":
        first, second = args.cases[args.game]["order"]
        if args.role == second:
            assert (
                args.out / "scratch" / args.game / first / "valid.json"
            ).is_file(), "Record first arm first"
        return live["capture"]["capture"](args)
    tools = live["helpers"](args)
    if args.mode == "pack":
        return live["verify"](args, tools, args.game, args.role)
    return study.summary(args, live, tools, plan, pin)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "book50", "book56"):
        label = "BENCH" if key == "benchmarks" else key.upper()
        cli.add_argument(key, type=lambda p: Path(p).resolve(), metavar=label)
    cli.add_argument("pin56", metavar="PIN56")
    cli.add_argument("comment", metavar="COMMENT", type=int)
    cli.add_argument("out", metavar="OUT", type=lambda p: Path(p).resolve())
    cli.add_argument(
        "--game", choices=("divarr", "twhols", "parking", "rolls", "rwheel", "notturn")
    )
    cli.add_argument("--role", choices=("parent", "candidate"))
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
