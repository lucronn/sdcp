"""Play both archived rewrites of each game in clean 30-second SDK episodes."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


REFERENCE = "d8a79e7a25745a919d74ac05962f235624fe8a9e3909efd2b226713c3fbc1649"
KITS = {
    "runner": "ff19cc8ab1d4fed510d147dd3719e0fb6420032a56f30c99b994e3ea3a2ff3c8",
    "drag": "006a6425fdf257e28f53dabcd99a7c72dcbbabac83d8133548f0f34abe2d7b64",
    "aim": "94e747537c516f41dd77943f40dee43a855bec063e65362613ae1581f15bd0c8",
}
PRACTICE = "bar-redraw-20261227/trial/installed"
CAMERA = "unfamiliar-paddle/play.py"
BRIEFS = "number-instructions/independent.json"
FAMILIES = ("runner", "drag", "aim", "columns", "discs", "field")
CASES = tuple(f"{family}-{version}" for family in FAMILIES for version in (1, 2))


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, result):
    with path.open("x") as stream:
        print(json.dumps(result, indent=2, allow_nan=False), file=stream)


def sources(args):
    earlier = run_path(str(args.benchmarks / "rewritten-controls/play.py"))
    pointers = earlier["sources"](args.runs, args.state)
    boards = args.state / "kaggle-board_starts-20261228/qualified/kits"
    return dict(runner=args.runs / "runner-approach-20261226/kit",
                drag=pointers["drag"][0], aim=pointers["aim"][0],
                columns=boards / "columns", discs=boards / "discs",
                field=args.state / "kaggle-reveal_time-20261228/kits/wide")


def settings(benchmarks):
    assert digest(benchmarks / BRIEFS) == "490276fb82a784047a9e8fe49154065e695bb3c95fcd31d8592306cce53467de"
    briefs = read(benchmarks / BRIEFS)
    boards = read(benchmarks / "board-starts/freeze.json")["cases"]
    pointers = read(benchmarks / "rewritten-controls/freeze.json")["cases"]
    cases = boards | pointers
    cases["runner"] = dict(game="field-a", date="2026-12-26", salt="sdcp-runner-approach-a-20261226",
                           seed=3455533598, viewport=[800, 600], key="Space")
    registration = {}
    for label in CASES:
        name, version = label.split("-")
        old = cases[name]
        case = {k: old[k] for k in ("game", "date", "salt", "seed", "viewport", "key", "target") if k in old}
        case.update(seconds=30, kit=KITS.get(name, old.get("kit")))
        case.update(briefs[name][int(version) - 1])
        registration[label] = case
    return registration


def record(args, case, label):
    family = label.split("-")[0]
    original = sources(args)[family]
    fingerprint = run_path(str(args.benchmarks / "board-starts/play.py"))["fingerprint"]
    assert fingerprint(original) == case["kit"]
    driver = args.benchmarks / CAMERA
    project = args.runs / PRACTICE
    assert digest(driver) == "ec4b4069eff548521129b7c794bd7175d16b86e2646fb950eaa95e13f1c68cee"
    assert digest(project / "practice_notebook.py") == "9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8"
    play = run_path(str(driver))["play"]
    output = args.lab / args.side / label
    # Only the two text fields change, before the SDK launches the browser.
    with TemporaryDirectory(dir=args.lab) as stage:
        kit = Path(stage) / "kit"
        shutil.copytree(original, kit, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        assert fingerprint(kit) == case["kit"]
        registry = read(kit / "games.json")
        config = registry["games"][case["game"]]
        assert not config["published"] and registry["default_viewport"] == case["viewport"]
        config.update(controls=case["controls"], description=case["description"])
        (kit / "games.json").write_text(json.dumps(registry, indent=2) + "\n")
        play(project, kit, args.notebook, output, case["game"], case["seconds"] / 60, case["date"], case["salt"])
    practice = read(output / "practice.json")
    assert practice["notebook_sha256"] == digest(args.notebook)
    assert digest(output / "notebook/agent.py") == practice["source_sha256"]
    assert practice["steps"] == 149 and practice["seed"] == case["seed"]
    assert not any(practice[k] for k in ("dropped", "agent_errors", "refused"))
    assert not any(practice["missed_reply_clocks"].values())


def play(args, cases):
    output = args.lab / args.side
    output.mkdir(parents=True, exist_ok=True)
    registration = dict(cases=cases, notebook=digest(args.notebook), recorder=digest(Path(__file__)))
    assert (registration["notebook"] == REFERENCE) == (args.side == "reference")
    plan = output / "settings.json"
    if plan.exists():
        assert read(plan) == registration
    else:
        save(plan, registration)

    def run(label):
        print("Playing", args.side, label, flush=True)
        command = [sys.executable, "-I", "-B", Path(__file__).resolve(), "record", args.benchmarks, args.runs,
                   args.state, args.lab, args.side, args.notebook, "--only", label]
        with (output / (label + ".log")).open("x") as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        print(args.side, label, "exit", result.returncode, flush=True)
        return result.returncode

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        codes = list(pool.map(run, args.only or cases))
    if any(codes):
        raise SystemExit("Incomplete episodes. Inspect the individual logs.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("play", "record"))
    for key in ("benchmarks", "runs", "state", "lab"):
        cli.add_argument(key, type=lambda x: Path(x).resolve())
    cli.add_argument("side", choices=("reference", "trial"))
    cli.add_argument("notebook", type=lambda x: Path(x).resolve())
    cli.add_argument("--only", choices=CASES, nargs="+")
    cli.add_argument("--jobs", type=int, default=1)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    fixtures = settings(options.benchmarks)
    if options.mode == "play":
        play(options, fixtures)
    else:
        name, = options.only
        registration = read(options.lab / options.side / "settings.json")
        assert registration["notebook"] == digest(options.notebook)
        assert registration["recorder"] == digest(Path(__file__)) and registration["cases"] == fixtures
        record(options, fixtures[name], name)
