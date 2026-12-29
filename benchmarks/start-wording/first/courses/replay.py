"""Rebuild the local or returned player and replay every trial decision on its original request."""

import json
import sys
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

FREEZE = "7153d569597811525355670ab67046c5c58db7b54b73c164664796fd838281ba"


def frozen(lab, benchmarks):
    if sha256((lab / "freeze.json").read_bytes()).hexdigest() != FREEZE:
        raise ValueError("Wrong five-course freeze")
    fixture = run_path(str(Path(__file__).with_name("play.py")))
    plan = fixture["frozen"](lab, benchmarks)
    sys.path.insert(0, str(benchmarks / "board-starts"))
    return plan


def replay(lab, benchmarks, plan, local):
    import replay as boards

    for name, pin in boards.READERS.items():
        assert plan["readers"][name] == pin, name
    for name, case in plan["cases"].items():
        assert boards.fingerprint(lab / "kits" / name) == case["kit"], name

    trial = plan["notebooks"]["trial"]
    book = lab / ("trial/sdcp-contest.ipynb" if local else "returned/returned.ipynb")
    if local:
        assert boards.digest(book) == trial
    cells = ["".join(c["source"]) for c in boards.read(book)["cells"] if c["cell_type"] == "code"]
    assert len(cells) == 36 and sha256(json.dumps(cells).encode()).hexdigest() == plan["code"]

    # Restore the notebook in a clean directory and use the same SDK for all five camera replays.
    stage = Path.cwd()
    kit = lab / "kits/walk"
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / boards.CELLS, stage)
    sys.path[:0] = [str(stage), str(kit)]
    helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](cells[-2])
    assert len(modules) == 34 and len(helpers) == 8

    from gga import protocol

    assert protocol.API_VERSION == "1.3"
    turns = run_path(str(benchmarks / boards.CAMERA))["camera_turns"]
    games = {}
    for name, case in plan["cases"].items():
        folder = lab / "pairs" / (name + "-trial")
        games[name] = boards.replay(folder, case, trial, modules["agent.py"], turns)
        print(name, games[name]["matching_actions"], "identical actions", flush=True)
    loaded = receipts["loaded_files"](stage, modules, kit)
    required = {"agent.py", "crate_puzzle.py", "column_game.py", "minefield.py", "disc_board.py", "targeting.py"}
    assert required <= loaded.keys()
    totals = {key: sum(game[key] for game in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert totals == {"calls": 645, "matching_actions": 645, "verified_pictures": 2580, "receipts": 640}
    return dict(source="trial" if local else "returned", notebook=boards.digest(book), trial=trial,
                freeze_sha256=FREEZE, code_sha256=plan["code"],
                api=protocol.API_VERSION, cells=len(cells), modules=modules, loaded=sorted(loaded),
                native=helpers, readers=plan["readers"], games=games, **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--local", action="store_true", help="Replay the local trial before download")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run Python -I -B with assertions enabled")
    lab, benchmarks = args.lab.resolve(), args.benchmarks.resolve()
    plan = frozen(lab, benchmarks)
    with TemporaryDirectory(dir=args.output.parent) as stage, chdir(stage):
        result = replay(lab, benchmarks, plan, args.local)
    from play import save

    save(args.output, result)
    print(result["source"], result["matching_actions"], "identical actions")
