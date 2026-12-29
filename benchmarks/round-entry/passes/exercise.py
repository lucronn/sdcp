"""Run the pass checks against a freshly restored notebook and its compiled helpers."""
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
    source = args.book.read_bytes()
    program = ["".join(c["source"]) for c in json.loads(source)["cells"] if c["cell_type"] == "code"]
    sys.path[:0] = [str(stage), str(args.kit)]
    native = run_path(str(bench / "disc-captures/proof.py"))["compile_helpers"](program[-2])
    assert len(modules) == 34 and len(native) == 8
    prefix = [sys.executable, "-I", "-B"]
    if args.command == "tests":
        run([*prefix, HERE / "test_pass.py", stage, args.kit, bench / "round-entry",
             args.lab, args.output], check=True)
    else:
        out = stage / "positions.json"
        run([*prefix, HERE / "continuations.py", stage, args.kit, bench, out, "--seed", str(args.seed)], check=True)
        result = json.loads(out.read_bytes())
        assert all(modules[name] == pin for name, pin in result["modules"].items())
        result.update(notebook=sha256(source).hexdigest(), native=native)
        with args.output.open("x") as output:
            print(json.dumps(result, indent=2), file=output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("tests", "positions"))
    for key in ("benchmarks", "kit", "book", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("--seed", type=int)
    cli.add_argument("--lab", type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if args.command == "positions" and not args.seed:
        cli.error("Supply the frozen seed")
    if args.command == "tests" and not args.lab:
        cli.error("Supply the registered comparison directory")
    with TemporaryDirectory() as temp, chdir(temp):
        exercise(args, Path.cwd())
