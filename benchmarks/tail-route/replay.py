"""Restore the local or returned contest player and replay three ten-minute trial games."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


READERS = {
    "board-starts/play.py": "b29c212f9b0f4724fe3083c1feebd4308dd63af554d97a0d3306a50d526a1d10",
    "board-starts/replay.py": "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(lab, benchmarks, kit, local):
    manifest = lab / "freeze.json"
    registration = json.loads(manifest.read_bytes())
    judge = Path(__file__).with_name("compare.py")
    assert digest(judge) == registration["judge"] and digest(Path(__file__)) == registration["replay"]
    scorer = run_path(str(judge))
    ref = scorer["referee"](benchmarks)
    plan = scorer["frozen"](lab, ref)
    games = ref.fixture(kit)
    comparison = json.loads((lab / "comparison.json").read_bytes())
    assert comparison["freeze_sha256"] == digest(manifest) and comparison["eligible"]
    assert comparison["notebooks"] == plan["notebooks"] and comparison["cases"].keys() == plan["cases"].keys()

    for name, pin in READERS.items():
        assert digest(benchmarks / name) == pin, name
    boards = run_path(str(benchmarks / "board-starts/replay.py"))
    for name, pin in boards["READERS"].items():
        assert digest(benchmarks / name) == pin, name
    trial = plan["notebooks"]["trial"]
    book = lab / ("trial/sdcp-contest.ipynb" if local else "returned/returned.ipynb")
    if local:
        assert digest(book) == trial
    else:
        host = boards["read"](lab / "returned/hosted.json")
        assert host["status"] == "COMPLETE" and host["release_notebook"] == trial
        assert host["returned_sha256"] == digest(book)
    code = ["".join(c["source"]) for c in boards["read"](book)["cells"] if c["cell_type"] == "code"]
    assert len(code) == 36 and sha256(json.dumps(code).encode()).hexdigest() == plan["code"]
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / boards["CELLS"], stage)
    sys.path[:0] = [str(stage), str(kit)]
    helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(modules) == 34 and len(helpers) == 8

    turns = run_path(str(benchmarks / boards["CAMERA"]))["camera_turns"]
    replayed = {}
    for name, case in plan["cases"].items():
        folder = lab / name / "trial"
        card = comparison["cases"][name]["trial"]
        assert card["installed"]["modules_sha256"] == ref.manifest(modules)
        assert card["installed"]["notebook"] == trial and card["installed"]["code_sha256"] == plan["code"]
        assert card["evidence"] == {key: digest(folder / key) for key in ref.FILES}
        spec = dict(case, **games[case["game"]])
        spec["seconds"] = 600
        replayed[name] = boards["replay"](folder, spec, trial, modules["agent.py"], turns)
        assert replayed[name]["controls"] == card["actions"]
    loaded = receipts["loaded_files"](stage, modules, kit)
    assert {"agent.py", "growing_trail.py"} <= loaded.keys()
    totals = {key: sum(game[key] for game in replayed.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (8997, 8997, 35988, 8994)
    return dict(source="trial" if local else "returned", notebook=digest(book), trial=trial,
                freeze_sha256=digest(manifest), code_sha256=plan["code"], modules=modules,
                loaded=sorted(loaded), native=helpers, readers=READERS | boards["READERS"], games=replayed, **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(arg, type=lambda value: Path(value).resolve())
    cli.add_argument("--local", action="store_true", help="Replay the frozen build before the private download")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run Python -I -B with assertions enabled")
    with TemporaryDirectory() as stage, chdir(stage):
        result = check(args.lab, args.benchmarks, args.kit, args.local)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print(result["source"], result["matching_actions"], "identical actions")
