"""Register and replay six one-minute pairs with shared round controls."""

import json
import sys
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from zlib import crc32

SHORT_PRESS = "67c974d28caa2f6bd4bc14948349a0c79a09be6d79af5f8a559781bffa7d3de8"
PREVIOUS_HEADS = "ce6f20a4de9b6b2f2f9151e0d24e000dd6e6ae22fa787fd441642094b4ea671a"
PREVIOUS_DRAW = "099feb0f329a451b56dc34f663549e83eaf22ab4d9cf4378c793ff67251b8122"
FRESH = ("divarr", "parking", "rolls", "rwheel")


def registration(args, study, read, *, press):
    rounds = args.benchmarks / "round-entry"
    lock = read(args.out / "freeze.json")
    script = study.digest(Path(__file__))
    assert lock["scripts"]["study.py"] == script, "Changed round-permission study"
    study.HEADS = lock["heads"]
    plan = study.registration(args, read)
    assert read(args.out / "freeze.json", plan["freeze"]) == lock
    assert plan["names"] == lock["games"]

    grader = press.load(rounds / "round-clauses/blind.py", press.GRADER)
    grader.MIXED, grader.HEADS = lock["deck"], lock["heads"]
    path = args.out / "held-parent.json"
    held_parent = study.digest(path)
    parent = read(path, held_parent)
    assert parent["notebook"] == study.PARENT == lock["players"]["parent"]
    assert (parent["deck"], parent["heads"]) == (grader.MIXED, grader.HEADS)
    assert parent["reference"] == grader.HISTORICAL
    reference = read(rounds / "monochrome/words.json", grader.HISTORICAL)
    assert parent["camera"] == reference["camera"]
    chosen = press.choose(grader.examples(args.out), parent["results"])
    lines = dict(zip(FRESH, chosen, strict=True))

    previous = rounds / "short-press"
    heads = read(previous / "heads.json", PREVIOUS_HEADS)
    prior = read(previous / "registration.json", PREVIOUS_DRAW)
    lines["twhols"] = ("short-press", 5, heads[4])
    lines["notturn"] = ("short-press", 2, heads[1])
    plan.update(
        study=script,
        public_comment=args.comment,
        deck=grader.MIXED,
        held_parent=held_parent,
        previous_heads=PREVIOUS_HEADS,
    )
    salt = f"round-permission-{args.comment}"
    seeds = {case["seed"] for case in prior["games"].values()}
    for game, case in plan["games"].items():
        suite, number, text = lines[game]
        del case["heading_number"]
        case["instruction"] = dict(suite=suite, id=number)
        _, legend = case["usual_controls"].split("\n", 1)
        controls = f"Space is the only button. {text}\n{legend}"
        case["registry"]["controls"] = controls
        if game == "twhols":
            assert controls == prior["games"][game]["registry"]["controls"]
        seed = crc32(f"{salt}:{game}".encode())
        assert seed != case["seed"] and seed not in seeds, "Reused board"
        seeds.add(seed)
        case.update(salt=salt, seed=seed)
    return plan


def main(args):
    path = args.benchmarks / "round-entry/short-press/study.py"
    assert sha256(path.read_bytes()).hexdigest() == SHORT_PRESS, path
    spec = spec_from_file_location("short_press", path)
    press = module_from_spec(spec)
    spec.loader.exec_module(press)

    # Use the pinned runner's registration hook and challenger argument names.
    press.registration = partial(registration, press=press)
    args.book56, args.pin56 = args.book57, args.pin57
    return press.main(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "book50", "book57"):
        label = "BENCH" if key == "benchmarks" else key.upper()
        cli.add_argument(key, type=lambda p: Path(p).resolve(), metavar=label)
    cli.add_argument("pin57", metavar="PIN57")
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
