"""Run the compact player on the four issue 374 camera recordings."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


FREEZE = "0232a2e655b62b35368efbacde75ce9a5827ba49e6f6c48e6d96c63bbbfb2f9e"
CODE = "43eac308751314df3b178d6608defec645d175167c7193f0d46d06b8617a2d79"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(lab, benchmarks, kit, book, downloaded):
    referee = benchmarks / "board-starts/replay.py"
    assert digest(referee) == "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be"
    helpers = run_path(str(referee))
    driver = run_path(str(benchmarks / "rewritten-controls/play.py"))
    plan = driver["check"](lab, benchmarks)
    assert digest(lab / "freeze.json") == FREEZE
    assert digest(benchmarks / "rewritten-controls/play.py") == plan["driver"]
    for path, pin in helpers["READERS"].items():
        assert digest(benchmarks / path) == pin
    registration = json.loads((lab / "registration.json").read_bytes())
    assert digest(kit / "gga/protocol.py") == registration["protocol"]
    trial = plan["notebooks"]["trial"]
    # The recorded actions refer to their original player. The new player supplies the moves.
    assert trial == "76aac12877dc3e8c9271773c349aec3c96ea1f2a27ff0e8c3aea3a20c274e263"
    if not downloaded:
        assert digest(book) == "912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f"
    code = ["".join(c["source"]) for c in json.loads(book.read_bytes())["cells"] if c["cell_type"] == "code"]
    assert sha256(json.dumps(code).encode()).hexdigest() == CODE
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / helpers["CELLS"], stage)
    sys.path[:0] = [str(stage), str(kit)]
    native = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(modules) == 34 and len(native) == 8
    previous = json.loads((benchmarks / "rewritten-controls/local-replay.json").read_bytes())
    assert modules == previous["modules"]
    camera = run_path(str(benchmarks / helpers["CAMERA"]))["camera_turns"]
    games = {name: helpers["replay"](lab / "pairs" / (name + "-trial"), case, trial, modules["agent.py"], camera)
             for name, case in plan["cases"].items()}
    loaded = receipts["loaded_files"](stage, modules, kit)
    assert {"agent.py", "flap_flight.py", "flash_sequence.py", "directed.py", "targeting.py"} <= loaded.keys()
    totals = {key: sum(game[key] for game in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (671, 671, 2684, 667)
    assert games == previous["games"] and sorted(loaded) == previous["loaded"]
    return dict(source="download" if downloaded else "local", notebook=digest(book),
                recorded_notebook=trial, modules=modules,
                code=CODE, freeze_sha256=FREEZE, native=native, games=games, loaded=sorted(loaded), **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "book", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--downloaded", action="store_true")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    with TemporaryDirectory() as folder, chdir(folder):
        report = check(args.lab, args.benchmarks, args.kit, args.book, args.downloaded)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(report["source"], report["matching_actions"], "matched")
