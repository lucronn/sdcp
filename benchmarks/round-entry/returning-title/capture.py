"""Play one frozen practice case through the organizer's live notebook runner."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


CASES = {
    "dmissile": ("visual-cues", "9838e9cb725574231376b3531160677000147f37c7cb885353e92bc8ada9c87b", 600),
    "bwalls": ("first-round", "304326afaaef5ca4989b98f4d7fb88e547e3101402c9ecb7e4058b2b7b825f2e", 60),
    "liftup": ("first-round", "304326afaaef5ca4989b98f4d7fb88e547e3101402c9ecb7e4058b2b7b825f2e", 60),
}
BOOK = "c0eba70f69e8e5c5ec85eb878c41c87b59e89444ae79cbfb94b5aa3c27860782"


def capture(args):
    study, pin, seconds = CASES[args.game]
    rounds = args.benchmarks / "round-entry"
    registration = (rounds / study / "registration.json").read_bytes()
    assert sha256(registration).hexdigest() == pin
    case = dict(json.loads(registration)["games"][args.game], seconds=seconds)
    assert case["game"] == args.game and sha256(args.notebook.read_bytes()).hexdigest() == BOOK
    sys.path.insert(0, str(rounds / "one-key"))
    import panel
    from regrade import Judge

    folder = args.episodes / "scratch" / args.game / "candidate"
    folder.parent.mkdir(parents=True, exist_ok=True)
    with (folder.parent / "capture.log").open("x") as log:
        panel.play(args, case, args.notebook, folder, log)
    judge = Judge(args.benchmarks, args.kit, args.cache)
    player = judge.identity(args.notebook)
    assert player["notebook"] == BOOK
    judge.installed(folder / "notebook", player)
    card, _, _ = judge.measure(folder, case, "candidate", player)
    print(args.game, card["steps"], card["receipts"], card["calls"], card["relay_ms"], card["scores"][str(seconds)])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "source", "cache", "notebook", "episodes"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    cli.add_argument("game", choices=CASES)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    capture(cli.parse_args())
