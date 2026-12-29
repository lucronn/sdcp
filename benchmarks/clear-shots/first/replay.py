"""Verify 298 turns of the frozen aim experiment from the local or returned notebook."""

from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


FREEZE = "2b0f9819be9bc4e22433701a45a1872f59ff344f9bda00ad722437bd92073497"
READERS = {
    "board-starts/play.py": "b29c212f9b0f4724fe3083c1feebd4308dd63af554d97a0d3306a50d526a1d10",
    "board-starts/replay.py": "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be",
}


def check(lab, benchmarks, local):
    for name, pin in READERS.items():
        if sha256((benchmarks / name).read_bytes()).hexdigest() != pin:
            raise ValueError("Different replay source: " + name)
    sys.path.insert(0, str(benchmarks / "board-starts"))
    import replay as boards

    assert boards.digest(lab / "freeze.json") == FREEZE
    plan = boards.read(lab / "freeze.json")
    for name, field in (("play.py", "source"), ("arena.html", "arena")):
        assert boards.digest(Path(__file__).with_name(name)) == plan[field]
    for name, pin in boards.READERS.items():
        assert boards.digest(benchmarks / name) == pin
    cases = plan["cases"]
    assert set(cases) == {"icon", "word"}
    for name, case in cases.items():
        assert boards.fingerprint(lab / "kits" / name) == case["kit"]
        assert case["seconds"] == 30 and case["viewport"] == [640, 400]

    kit = lab / "kits/icon"
    stage = Path.cwd()
    trial = plan["notebooks"]["trial"]
    book = lab / ("trial/sdcp-contest.ipynb" if local else "returned/returned.ipynb")
    if local:
        assert boards.digest(book) == trial
    cells = ["".join(c["source"]) for c in boards.read(book)["cells"] if c["cell_type"] == "code"]
    assert sha256(json.dumps(cells).encode()).hexdigest() == plan["code"]
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / boards.CELLS, stage)
    sys.path[:0] = [str(stage), str(kit)]
    helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](cells[-2])
    assert len(modules) == 34 and len(helpers) == 8

    # Replay checks the serialized request bytes, agent identity, every JPEG,
    # applied action clock, and the exact tool and parameters at each decision.
    turns = run_path(str(benchmarks / boards.CAMERA))["camera_turns"]
    games = {}
    for name, case in cases.items():
        folder = lab / "pairs" / (name + "-trial") / "game"
        games[name] = boards.replay(folder, case, trial, modules["agent.py"], turns)
    loaded = receipts["loaded_files"](stage, modules, kit)
    assert {"agent.py", "targeting.py"} <= loaded.keys()
    totals = {key: sum(g[key] for g in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (298, 298, 1192, 296)
    return dict(source="trial" if local else "returned", notebook=boards.digest(book), trial=trial,
                freeze_sha256=FREEZE, code_sha256=plan["code"], modules=modules, loaded=sorted(loaded),
                native=helpers, readers=READERS | boards.READERS, games=games, **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--local", action="store_true", help="Replay the original trial instead of the download")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    with TemporaryDirectory() as stage:
        lab, benchmarks = args.lab.resolve(), args.benchmarks.resolve()
        with chdir(stage):
            result = check(lab, benchmarks, args.local)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print(result["source"], result["matching_actions"], "identical actions")
