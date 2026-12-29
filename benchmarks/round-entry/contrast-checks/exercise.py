"""Restore one packaged player, then run the recorded or generated games offline."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent


def exercise(args, stage):
    bench = args.benchmarks
    helpers = run_path(str(bench / "board-starts/replay.py"))
    for file, expected in helpers["READERS"].items():
        assert sha256((bench / file).read_bytes()).hexdigest() == expected
    receipts = run_path(str(bench / "notebook-receipts/replay.py"))
    modules = receipts["restore"](args.book, bench / helpers["CELLS"], stage)
    raw = args.book.read_bytes()
    code = ["".join(c["source"]) for c in json.loads(raw)["cells"] if c["cell_type"] == "code"]
    sys.path[:0] = [str(stage), str(args.kit)]
    native = run_path(str(bench / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(modules) == 34 and len(native) == 8
    if args.command == "tests":
        run([sys.executable, "-I", "-B", HERE / "test_samples.py", stage, args.kit,
             bench / "round-entry", args.lab, args.output], check=True)
        return

    import agent
    import disc_board

    assert disc_board.native_chooser() is not None
    player = run_path(str(HERE.parent / "passes/continuations.py"), init_globals=dict(agent=agent))
    moves = run_path(str(bench / "disc-placement/assess.py"))["moves"]
    referee = run_path(str(HERE / "games.py"))
    games = []
    for i in range(referee["COUNT"]):
        game = referee["play"](args.seed, i, player, moves)
        games.append(game)
        print(referee["grade"](game, args.seed, i, moves), flush=True)
    report = referee["report"](games, args.seed, moves)
    loaded = receipts["loaded_files"](stage, modules, args.kit)
    assert "disc_board.py" in loaded
    result = dict(notebook=sha256(raw).hexdigest(), modules=modules, native=native, loaded=sorted(loaded),
                  seed=args.seed, games=games, report=report)
    with args.output.open("x") as output:
        print(json.dumps(result, separators=(",", ":")), file=output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("tests", "games"))
    for field in ("benchmarks", "kit", "book", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("--lab", type=lambda p: Path(p).resolve())
    cli.add_argument("--seed", type=int)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if args.command == "games" and not args.seed:
        cli.error("Supply the registered seed")
    if args.command == "tests" and not args.lab:
        cli.error("Supply the prior 45-second comparison")
    with TemporaryDirectory() as temp, chdir(temp):
        exercise(args, Path.cwd())
