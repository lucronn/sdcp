"""Replay the drag and aim cameras from the installed trial or private CPU download."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


judge = run_path(str(Path(__file__).with_name("compare.py")))
driver = judge["driver"]
read, digest = driver["read"], driver["digest"]


def replay(lab, benchmarks, kit, plan, score, local):
    assert digest(kit / "gga/protocol.py") == judge["PROTOCOL"]
    helpers = run_path(str(benchmarks / "board-starts/replay.py"))
    for path, pin in helpers["READERS"].items():
        assert digest(benchmarks / path) == pin, path
    trial = plan["notebooks"]["trial"]
    book = lab / ("trial/sdcp-contest.ipynb" if local else "returned/returned.ipynb")
    if local:
        assert digest(book) == trial
    else:
        receipt = read(lab / "returned/hosted.json")
        assert receipt["status"] == "COMPLETE" and receipt["is_private"] is True
        assert all(receipt[key] is False for key in ("enable_internet", "enable_gpu", "enable_tpu"))
        assert receipt["release_notebook"] == trial and receipt["returned_sha256"] == digest(book)
    code = ["".join(cell["source"]) for cell in read(book)["cells"] if cell["cell_type"] == "code"]
    assert sha256(json.dumps(code).encode()).hexdigest() == plan["code"]
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / helpers["CELLS"], stage)
    sys.path[:0] = [str(stage), str(kit)]
    native = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(native) == 8
    if not local:
        assert sorted(native) == sorted(receipt["compiled_helpers_in_output"]) and len(code) == receipt["source_cells"]
    camera = run_path(str(benchmarks / helpers["CAMERA"]))["camera_turns"]
    games = {}
    for name, case in plan["cases"].items():
        folder = lab / "pairs" / f"{name}-trial"
        card = score["games"][name]["trial"]
        assert card["notebook"] == trial and card["agent"] == modules["agent.py"]
        assert all(digest(folder / path) == pin for path, pin in card["evidence"].items())
        game = helpers["replay"](folder, case, trial, modules["agent.py"], camera)
        assert game["controls"] == card["calls"] and game["ordered_requests"] == card["ordered_requests"]
        games[name] = game
    loaded = receipts["loaded_files"](stage, modules, kit)
    assert {"agent.py", "directed.py", "targeting.py"} <= loaded.keys()
    totals = {key: sum(game[key] for game in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (298, 298, 1192, 296)
    return dict(source="local" if local else "download", notebook=digest(book), trial=trial,
                freeze_sha256=score["freeze_sha256"], code=plan["code"], modules=modules,
                native=native, games=games, loaded=sorted(loaded), **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(arg, type=lambda s: Path(s).resolve())
    cli.add_argument("--local", action="store_true")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use Python -I -B with assertions enabled")
    plan, score = judge["checked"](args.lab, args.benchmarks)
    with TemporaryDirectory() as folder, chdir(folder):
        report = replay(args.lab, args.benchmarks, args.kit, plan, score, args.local)
    driver["save"](args.output, report)
    print(report["source"], report["matching_actions"], "matched")
