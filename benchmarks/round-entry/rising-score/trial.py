"""Run the rising-counter experiment only on its nine recorded practice games."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TAP_DRAW = "262c0dcb2cf89a89f7e2fab6682d3bfe1257b6bef449c4ed5c8324812cafe4c1"


def panel(args):
    rounds = args.benchmarks / "round-entry"
    sys.path.insert(0, str(rounds / "tap-response"))
    from board_trial import inputs

    judge, previous, player = inputs(args)
    from panel import digest, read

    path = rounds / "score-feedback/registration.json"
    assert digest(path) == TAP_DRAW
    plan = read(path)
    assert digest(path.with_name("freeze.json")) == plan["freeze"]
    games = previous["games"].copy()
    for name in plan["names"]:
        case = plan["games"][name]
        if case["group"] == "tap":
            folder = path.parent / "games" / name
            assert read(folder / "replay.json")["result"] == digest(folder / "result.json")
            assert read(folder / "result.json")["registration"] == TAP_DRAW
            games[name] = case
    assert len(games) == 9
    return judge, dict(games=games, names=list(games)), player


def arguments(task):
    for field in ("benchmarks", "kit", "source", "cache", "build", "results"):
        task.add_argument(field, type=lambda path: Path(path).resolve())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    arguments(parser)
    parser.add_argument("scratch", type=lambda path: Path(path).resolve())
    parser.add_argument("names", nargs="+")
    parser.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    args = parser.parse_args()
    judge, plan, player = panel(args)
    from board_trial import record

    record(args, judge, plan, player, "rise")
