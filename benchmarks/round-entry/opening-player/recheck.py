"""Run the unchanged panel evaluator on the published revision 62 descriptions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


PREVIOUS = "e62230e40223cd1ef213ed4e5df3d97fd1f8b40eea153c115ed33f2c890914a0"


def recheck(args):
    rounds = args.benchmarks / "round-entry"
    prior = rounds / "round-modifiers"

    def pinned(name, digest):
        data = (prior / name).read_bytes()
        assert sha256(data).hexdigest() == digest
        return json.loads(data)

    result = pinned("outcome.json", PREVIOUS)
    lock = pinned("freeze.json", result["freeze"])
    goals = prior / "objectives.json"
    assert sha256(goals.read_bytes()).hexdigest() == lock["objectives"]
    evaluator = rounds / "scoring-conditions/briefs.py"
    assert sha256(evaluator.read_bytes()).hexdigest() == lock["scripts"]["briefs.py"]
    players = dict(panel=lock["players"]["candidate"], candidate=args.pin)
    assert players["panel"] != players["candidate"]
    replay = dict(players=players, objectives=lock["objectives"], scripts=lock["scripts"])
    with TemporaryDirectory() as folder:
        args.evidence = Path(folder)
        (args.evidence / "objectives.json").write_bytes(goals.read_bytes())
        (args.evidence / "freeze.json").write_text(json.dumps(replay))
        return run_path(str(evaluator))["evaluate"](args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve(), metavar=field.upper())
    cli.add_argument("pin", metavar="PIN")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(recheck(args), indent=2, allow_nan=False))
