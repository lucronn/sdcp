"""Register and replay six paired one-minute trials on new instructions and boards."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from zlib import crc32

ROUND_CLAUSES = "11a2e7c7295769a09e6d007eabfab0ebcb8190e1d1da52403d002aa1753a7ebd"


def main(args):
    path = args.benchmarks / "round-entry/round-clauses/study.py"
    assert sha256(path.read_bytes()).hexdigest() == ROUND_CLAUSES, (
        "Changed round-clauses study"
    )
    spec = spec_from_file_location("round_clauses", path)
    study = module_from_spec(spec)
    spec.loader.exec_module(study)

    # The pinned study calls its challenger book51 and uses HEADS in both
    # registration and replay. Configure this private module for the new draw.
    args.book51, args.pin51 = args.book55, args.pin55
    live = study.setup(args)
    lock = live["read"](args.out / "freeze.json")
    script = study.digest(Path(__file__))
    assert lock["scripts"]["study.py"] == script, "Changed repeated-controls study"
    study.HEADS = lock["heads"]
    assert study.HEADS == study.digest(args.out / "heads.json"), "Changed headings"
    plan = study.registration(args, live["read"])
    plan.update(study=script, public_comment=args.comment)
    salt = f"repeated-controls-{args.comment}"
    for game, case in plan["games"].items():
        seed = crc32(f"{salt}:{game}".encode())
        assert seed != case["seed"], "Reused original board"
        case.update(salt=salt, seed=seed)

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
    for key in ("benchmarks", "kit", "source", "cache", "book50", "book55"):
        label = "BENCH" if key == "benchmarks" else key.upper()
        cli.add_argument(key, type=lambda p: Path(p).resolve(), metavar=label)
    cli.add_argument("pin55", metavar="PIN55")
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
