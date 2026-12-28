"""Restore the candidate or offline return in isolation and play its four recorded trials."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


FREEZE = "b1482db900f0e93725095d0f289890ef3ddf24fb2726cc8557406c9cf10c42e8"
CODE = "8e96c8c62a2ede66284dc0ee9e8eb963e0f36fa396b645a25f71d51c08b56aaf"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(lab, benchmarks, local):
    referee = benchmarks / "board-starts/replay.py"
    assert digest(referee) == "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be"
    helpers = run_path(str(referee))
    plan = json.loads((lab / "freeze.json").read_bytes())
    assert digest(lab / "freeze.json") == FREEZE
    assert digest(Path(__file__).with_name("play.py")) == plan["driver"]
    for path, pin in helpers["READERS"].items():
        assert digest(benchmarks / path) == pin
    for name, case in plan["cases"].items():
        assert helpers["fingerprint"](lab / "kits" / name) == case["kit"]
    kit = lab / "kits/walk"
    trial = plan["notebooks"]["trial"]
    book = lab / ("trial/sdcp-contest.ipynb" if local else "returned/returned.ipynb")
    if local:
        assert digest(book) == trial
    code = ["".join(c["source"]) for c in json.loads(book.read_bytes())["cells"] if c["cell_type"] == "code"]
    assert sha256(json.dumps(code).encode()).hexdigest() == CODE
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / helpers["CELLS"], stage)
    sys.path[:0] = [str(stage), str(kit)]
    native = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(modules) == 34 and len(native) == 8
    camera = run_path(str(benchmarks / helpers["CAMERA"]))["camera_turns"]
    games = {name: helpers["replay"](lab / "pairs" / (name + "-trial"), case, trial, modules["agent.py"], camera)
             for name, case in plan["cases"].items()}
    loaded = receipts["loaded_files"](stage, modules, kit)
    assert {"agent.py", "crate_puzzle.py", "column_game.py", "disc_board.py", "minefield.py"} <= loaded.keys()
    totals = {key: sum(game[key] for game in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (496, 496, 1984, 492)
    return dict(source="local" if local else "download", notebook=digest(book), trial=trial, modules=modules,
                code=CODE, freeze_sha256=FREEZE, native=native, games=games, loaded=sorted(loaded), **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--local", action="store_true")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    with TemporaryDirectory() as folder, chdir(folder):
        report = check(args.lab, args.benchmarks, args.local)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(report["source"], report["matching_actions"], "matched")
