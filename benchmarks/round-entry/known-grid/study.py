"""Compare the selected player and a challenger on three repeated boards and four new draws."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


GAME = "forfour"
DRAWS = ("clear1", "junction", "clear4", "fresh1", "fresh2", "fresh3", "fresh4")
RETAINED = {"clear1": "fresh1", "junction": "fresh3", "clear4": "fresh4"}
STUDY = "52206a1a1d0ba5dd537f501634ffa13d625932d43cbed22637115bdffa0b1818"
PARENT = "489efcbec98d6fbc8f3d5ac9d3902016703e8155a93dbfbe268853cb65213194"
SOURCE = "d09ccc92c8b1f80bb864ada33601a9b971339c52f76c836fd487ba49de68a9ea"
SHORT_PRESS = "67c974d28caa2f6bd4bc14948349a0c79a09be6d79af5f8a559781bffa7d3de8"
STEERING = "bdc7d661833d0c0c07b861658b3badf876f311a1094f6ae1b652a4ce53f6a5f3"
SALT = "known-grid-{comment}-{draw}"


def registration(args, read):
    root = args.evidence
    freeze = sha256((root / "freeze.json").read_bytes()).hexdigest()
    lock = read(root / "freeze.json", freeze)
    assert lock["scripts"]["study.py"] == sha256(Path(__file__).read_bytes()).hexdigest()
    assert lock["players"] == args.pins and lock["salt"] == SALT
    assert lock["source"] == SOURCE and lock["draws"] == list(DRAWS)
    assert type(args.comment) is int and args.comment > 0
    source = read(args.benchmarks / "round-entry/opening-player/registration.json", SOURCE)
    assert source["players"]["candidate"] == args.pins["parent"] == PARENT
    original = source["games"][GAME]
    assert original["game"] == GAME and original["seconds"] == 60
    index = DRAWS.index(args.draw)
    previous = args.benchmarks / "round-entry/guide-mark"
    result = read(previous / "outcome.json", STUDY)
    assert result["notebook"] == PARENT and lock["study"] == STUDY
    if args.draw in RETAINED:
        draw = RETAINED[args.draw]
        summary = read(previous / draw / "summary.json", result["pairs"][draw]["summary"])
        reference = read(previous / draw / "registration.json", summary["registration"])["games"][GAME]
        salt = reference["salt"]
        seed = crc32(f"{salt}:{GAME}".encode())
        assert reference == dict(original, salt=salt, seed=seed, order=reference["order"])
        assert seed == result["pairs"][draw]["seed"]
    else:
        salt = SALT.format(comment=args.comment, draw=args.draw)
        seed = crc32(f"{salt}:{GAME}".encode())
        assert all(row["seed"] != seed for row in result["pairs"].values())
    order = ["candidate", "parent"] if index % 2 else ["parent", "candidate"]
    case = dict(original, salt=salt, seed=seed, order=order)
    return dict(freeze=freeze, public_comment=args.comment, players=args.pins, draw=args.draw,
                names=[GAME], games={GAME: case})


def main(args):
    rounds = args.benchmarks / "round-entry"
    loader = rounds / "short-press/study.py"
    assert sha256(loader.read_bytes()).hexdigest() == SHORT_PRESS
    load = run_path(str(loader))["load"]
    steering = load(rounds / "steering-return/study.py", STEERING)
    runner = load(rounds / "opening-timing/study.py", steering.RUNNER)
    # The earlier runner binds the organizer's source, SDK, cameras and capture order.
    runner.PARENT = PARENT
    runner.registration = registration
    runner.summary = steering.summary
    args.book50, args.book52, args.pin52 = args.parent, args.candidate, args.pin
    args.game = GAME
    args.out = args.evidence / args.draw
    if args.mode == "register":
        args.out.mkdir(exist_ok=True)
    return runner.main(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "parent", "candidate"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("comment", type=int)
    cli.add_argument("evidence", type=lambda p: Path(p).resolve())
    cli.add_argument("draw", choices=DRAWS)
    cli.add_argument("--role", choices=("parent", "candidate"))
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if (options.mode in ("record", "pack")) != bool(options.role):
        cli.error("Use --role for recording and packing only")
    print(json.dumps(main(options), indent=2, allow_nan=False))
