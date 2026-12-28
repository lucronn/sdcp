"""Check three minefield cameras against the local or returned trial notebook."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from play import digest, fingerprint, read, save


FREEZE = "ea9a1fe02e198ff301c6712045797899a21cd796d756a3db8b03cd14f09de996"
CODE = "b2da80f6396a2c7b61e0d9636733362be1a68d8569fbcec83ba4e10ce5b66d21"
CELLS = "submission-output/compact-policy-sources/notebook_imports.py"
CAMERA = "unfamiliar-paddle/camera_replay.py"
READERS = {
    CELLS: "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
    CAMERA: "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb",
    "notebook-receipts/replay.py": "68f60c7ce9a437c2d1e52ed19d855fcaa0f18a4bdfe6fa375ebaa9a4212d127b",
    "disc-captures/proof.py": "091df0a640430ff56885922a2030b606102ba4e2c74e6b7974c0411b382b7e25",
}


def check(lab, benchmarks, local):
    original = benchmarks / "board-starts/replay.py"
    assert digest(original) == "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be"
    replay = run_path(str(original))["replay"]
    assert digest(lab / "freeze.json") == FREEZE
    plan = read(lab / "freeze.json")
    trial = plan["notebooks"]["trial"]
    assert digest(Path(__file__).with_name("play.py")) == plan["source"]
    for path, pin in READERS.items():
        assert digest(benchmarks / path) == pin, path
    for name, case in plan["cases"].items():
        assert fingerprint(lab / "kits" / name) == case["kit"], name
    kit = lab / "kits/wide"
    book = lab / ("trial/sdcp-contest.ipynb" if local else "returned/returned.ipynb")
    if local:
        assert digest(book) == trial
    code = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    assert sha256(json.dumps(code).encode()).hexdigest() == CODE
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / CELLS, stage)
    sys.path[:0] = [str(stage), str(kit)]
    compile_helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"]
    helpers = compile_helpers(code[-2])
    assert len(modules) == 34 and len(helpers) == 8
    camera_turns = run_path(str(benchmarks / CAMERA))["camera_turns"]
    games = {name: replay(lab / "pairs" / (name + "-trial"), case, trial, modules["agent.py"], camera_turns)
             for name, case in plan["cases"].items()}
    loaded = receipts["loaded_files"](stage, modules, kit)
    assert {"agent.py", "minefield.py", "action_receipt.py"} <= loaded.keys()
    totals = {key: sum(g[key] for g in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (472, 472, 1888, 469)
    return dict(source="trial" if local else "returned", notebook=digest(book), trial=trial,
                freeze_sha256=FREEZE, code_sha256=CODE, modules=modules, loaded=sorted(loaded),
                native=helpers, readers=READERS, games=games, **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--local", action="store_true", help="Replay the original trial before download")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    lab, benchmarks = args.lab.resolve(), args.benchmarks.resolve()
    with TemporaryDirectory() as stage, chdir(stage):
        report = check(lab, benchmarks, args.local)
    save(args.output, report)
    print(report["source"], report["matching_actions"], "identical actions")
