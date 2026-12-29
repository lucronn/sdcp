"""Exercise one rebuilt notebook per process with its own native helpers."""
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


def replay(args, helpers, pin, modules):
    record = json.loads((args.lab / "results.json").read_bytes())
    role, = (who for who, card in record["players"].items() if card["notebook"] == pin)
    card = record["players"][role]
    case = record["case"]
    assert card["agent"] == modules["agent.py"] and case["seconds"] == 45
    folder = args.lab / "pairs" / ("discs-" + role)
    for path, expected in card["evidence"].items():
        assert sha256((folder / path).read_bytes()).hexdigest() == expected
    camera = run_path(str(args.benchmarks / helpers["CAMERA"]))["camera_turns"]
    checked = helpers["replay"](folder, dict(case, **case["registry"]), pin, card["agent"], camera)
    assert checked["controls"] == card["calls"] and checked["ordered_requests"] == card["ordered_requests"]
    assert checked["matching_actions"] == card["steps"] == 224
    return dict(role=role, game=checked)


def exercise(args, stage):
    bench = args.benchmarks
    helpers = run_path(str(bench / "board-starts/replay.py"))
    for path, signature in helpers["READERS"].items():
        assert sha256((bench / path).read_bytes()).hexdigest() == signature, path
    receipts = run_path(str(bench / "notebook-receipts/replay.py"))
    modules = receipts["restore"](args.book, bench / helpers["CELLS"], stage)
    raw = args.book.read_bytes()
    pin = sha256(raw).hexdigest()
    sys.path[:0] = [str(stage), str(args.kit)]
    cells = ["".join(c["source"]) for c in json.loads(raw)["cells"] if c["cell_type"] == "code"]
    native = run_path(str(bench / "disc-captures/proof.py"))["compile_helpers"](cells[-2])
    assert len(native) == 8 and len(modules) == 34
    if args.command == "tests":
        run([sys.executable, "-I", "-B", HERE / "test_marked.py", stage, args.kit,
             bench / "round-entry", args.lab, args.output], check=True)
        return
    if args.command == "positions":
        import agent
        import disc_board

        assert disc_board.native_chooser() is not None
        moves = run_path(str(bench / "disc-placement/assess.py"))["moves"]
        result = run_path(str(HERE / "positions.py"))["run"](
            args.seed, disc_board.DiscPlayer, agent.game_thumbnail, moves)
    else:
        result = replay(args, helpers, pin, modules)
    loaded = receipts["loaded_files"](stage, modules, args.kit)
    assert "disc_board.py" in loaded
    with args.output.open("x") as out:
        print(json.dumps(dict(notebook=pin, modules=modules, loaded=sorted(loaded), native=native,
                              **result), indent=2), file=out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=["tests", "positions", "replay"])
    for field in ("benchmarks", "kit", "book", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("--seed", type=int)
    cli.add_argument("--lab", type=lambda p: Path(p).resolve())
    entry = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if entry.command == "positions":
        if not entry.seed or entry.seed < 1:
            cli.error("Supply the frozen seed")
    elif not entry.lab:
        cli.error("Supply the restored recording directory")
    with TemporaryDirectory() as temp, chdir(temp):
        exercise(entry, Path.cwd())
