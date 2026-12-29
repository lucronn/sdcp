"""Run a notebook from isolated files against both recorded browser games."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay(root, benchmarks, kit, book, role, downloaded=False):
    driver = run_path(str(Path(__file__).with_name("play.py")))
    plan = driver["plan"](root, benchmarks)
    assert plan == driver["read"](root / "browser.json")
    recorded = plan["notebooks"][role]
    if downloaded:
        assert role == "trial" and recorded == "2ae4f5a713ad5d0abd0a3a4d372ea869b495063140b60bd3c9830561a8baa84d"
    else:
        assert digest(book) == recorded
    driver["check_sdk"](benchmarks, kit)
    helper = benchmarks / "board-starts/replay.py"
    assert digest(helper) == "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be"
    reader = run_path(str(helper))
    for path, expected in reader["READERS"].items():
        assert digest(benchmarks / path) == expected
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    code = ["".join(c["source"]) for c in driver["read"](book)["cells"] if c["cell_type"] == "code"]
    code_hash = sha256(json.dumps(code).encode()).hexdigest()
    if downloaded:
        assert code_hash == "f13285b91df4e2b29f0022922f47c3ef4a97b2a5e511ba5d5fc28d5b089458f7"
    stage = Path.cwd()
    modules = receipts["restore"](book, benchmarks / reader["CELLS"], stage)
    if role == "trial":
        assert modules["ring_stack.py"] == driver["read"](root / "registration.json")["player"]
    sys.path[:0] = [str(stage), str(kit)]
    native = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(modules) == 34 and len(native) == 8
    camera = run_path(str(benchmarks / reader["CAMERA"]))["camera_turns"]
    games = {}
    for name, case in plan["cases"].items():
        folder = root / "pairs" / f"{name}-{role}"
        games[name] = reader["replay"](folder, case, recorded, modules["agent.py"], camera)
    loaded = receipts["loaded_files"](stage, modules, kit)
    assert {"agent.py", "ring_stack.py"} <= loaded.keys()
    totals = {key: sum(game[key] for game in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (388, 388, 1552, 386)
    return dict(notebook=digest(book), cells=code_hash,
                reader=modules["ring_stack.py"], loaded=sorted(loaded), helpers=sorted(native),
                games=games, **totals)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("root", "benchmarks", "kit", "book", "output"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    parser.add_argument("--role", choices=("parent", "trial"), default="trial")
    parser.add_argument("--downloaded", action="store_true", help="Check a Kaggle copy by its source cells")
    args = parser.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        parser.error("Use -I -B with assertions enabled")
    with TemporaryDirectory() as folder, chdir(folder):
        result = replay(args.root, args.benchmarks, args.kit, args.book, args.role, args.downloaded)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2), file=out)
    print(args.role, result["matching_actions"], "matched")
