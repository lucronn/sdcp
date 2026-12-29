"""Rebuild five published practice kits, replace one sentence, and play both notebooks."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copytree, ignore_patterns
import sys


PARENT = "d9a1ba85f19499150a1523cfe05c57cbad0404776547bbae0c46b8d26fa991d8"
ORIGINALS = {
    "board-buttons/freeze.json": "d9543daa0e7243b388244a2ac7d30836560211469234be2d1f541314320e1b42",
    "clear-shots/freeze.json": "f971f83e3508350d755d6a70d4eaf5e4cec5c9525ab223a84508e5e7c0a04947",
}
INSTRUCTIONS = {
    "walk": "Start by clicking Play.",
    "columns": "To begin, click the Start button.",
    "field": "Begin by clicking Start.",
    "discs": "To start, click the Play button.",
    "word": "Start by clicking Start.",
}
READERS = (
    "board-buttons/compare.py", "board-starts/discs.py", "board-starts/outcomes.py",
    "crate-pushing/score.py", "disc-placement/assess.py", "four-in-a-row/review.py",
    "pictured-minefield/responsive-grid/referee.py", "pictured-minefield/visible-help/score.py",
    "notebook-receipts/replay.py", "submission-output/compact-policy-sources/notebook_imports.py",
    "disc-captures/proof.py",
)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def originals(benchmarks):
    for name, pin in ORIGINALS.items():
        if digest(benchmarks / name) != pin:
            raise ValueError("Changed published freeze: " + name)
    boards, shots = [json.loads((benchmarks / name).read_bytes()) for name in ORIGINALS]
    readers = {
        **shots["readers"],
        "board-buttons/play.py": boards["buttons"],
        "board-buttons/start.html": boards["title"],
        "clear-shots/play.py": shots["source"],
        "clear-shots/arena.html": shots["arena"],
        "clear-shots/compare.py": shots["judge"],
        "unfamiliar-paddle/play.py": boards["recorder"],
    }
    for name, pin in readers.items():
        if digest(benchmarks / name) != pin:
            raise ValueError("Changed benchmark: " + name)
    readers.update({name: digest(benchmarks / name) for name in READERS})
    sources = dict(originals=ORIGINALS, readers=readers, runner=digest(Path(__file__)),
                   source=boards["source"], practice=boards["practice"], recorder=boards["recorder"])
    return sources, dict(boards["cases"], word=shots["cases"]["word"])


def controls(name, case):
    _, rest = case["controls"].split(". ", 1)
    return INSTRUCTIONS[name] + " " + rest


def frozen(lab, benchmarks):
    plan = json.loads((lab / "freeze.json").read_bytes())
    sources, original = originals(benchmarks)
    if any(plan[k] != value for k, value in sources.items()):
        raise ValueError("Different runner or readers")
    if plan["notebooks"]["parent"] != PARENT or plan["notebooks"]["trial"] == PARENT:
        raise ValueError("Different player pair")
    if list(plan["cases"]) != list(INSTRUCTIONS):
        raise ValueError("Changed courses or order")
    for name, case in plan["cases"].items():
        old = original[name]
        if case != dict(old, controls=controls(name, old), kit=case["kit"]):
            raise ValueError("Changed course: " + name)
    return plan


def stage_word(benchmarks, sdk, kit, runner):
    shots = run_path(str(benchmarks / "clear-shots/play.py"))
    copytree(sdk, kit, ignore=ignore_patterns("assets", "games.json", "__pycache__", ".git"))
    config = shots["layout"]("word")
    entry = kit / "assets" / config["entry"]
    entry.parent.mkdir(parents=True)
    entry.write_text(shots["ARENA"].read_text().replace("MENU_WORD", "true"))
    registry = dict(default_minutes=1, default_viewport=shots["VIEWPORT"], games={"aim": config})
    runner["save"](kit / "games.json", registry)


def freeze(args):
    sources, original = originals(args.benchmarks)
    runner = run_path(str(args.benchmarks / "board-starts/play.py"))
    if digest(args.parent) != PARENT or digest(args.trial) == PARENT:
        raise ValueError("Expected the selected tile notebook and a new trial")
    if digest(args.runs / runner["PRACTICE"] / "practice_notebook.py") != sources["practice"]:
        raise ValueError("Different practice runner")
    cells = ["".join(c["source"]) for c in runner["read"](args.trial)["cells"] if c["cell_type"] == "code"]
    plan = dict(notebooks=dict(parent=PARENT, trial=digest(args.trial)),
                code=sha256(json.dumps(cells).encode()).hexdigest(), cases={}, **sources)
    buttons = run_path(str(args.benchmarks / "board-buttons/play.py"))
    sdk = args.runs / runner["SDK"]
    for name, case in original.items():
        kit = args.lab / "kits" / name
        if name == "word":
            stage_word(args.benchmarks, sdk, kit, runner)
        else:
            source = args.runs / runner["CASES"][name][0]
            buttons["stage"](source, sdk, kit, case["label"], *case["center"], runner)
        # Compare the entire original kit, including the old controls, before changing one field.
        if runner["fingerprint"](kit) != case["kit"]:
            raise ValueError("Original kit differs: " + name)
        registry = kit / "games.json"
        data = runner["read"](registry)
        config = data["games"][case["game"]]
        if config["controls"] != case["controls"]:
            raise ValueError("Unexpected controls: " + name)
        config["controls"] = controls(name, case)
        registry.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
        plan["cases"][name] = dict(case, controls=config["controls"], kit=runner["fingerprint"](kit))
    runner["save"](args.lab / "freeze.json", plan)
    print(digest(args.lab / "freeze.json"), plan["notebooks"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play"))
    for field in ("lab", "runs", "benchmarks", "parent", "trial"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--only", nargs="+", choices=[k + "-" + r for k in INSTRUCTIONS for r in ("parent", "trial")])
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run Python -I -B with assertions enabled")
    if args.command == "freeze":
        freeze(args)
    else:
        frozen(args.lab, args.benchmarks)
        runner = run_path(str(args.benchmarks / "board-starts/play.py"))
        runner["play"](args)
