"""Freeze two earlier pointer introductions and run both notebooks in fresh organizer processes."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys


PARENT = "20ad02903e449c418e57c02b1fb8cd13f876a3cfe1499a44bbcd66a4f07d4f72"
PINS = {
    "opening-actions/play.py": "b4a8caa33a73b168d8e46f505320f55fa231a9d8d2408624d768c72674bfd048",
    "opening-actions/browser-freeze.json": "2232ba830a9e3340b0a681662cdb7aba2490c59f4620aaa5fdf7f3ff27ccd7ed",
    "number-instructions/independent.json": "490276fb82a784047a9e8fe49154065e695bb3c95fcd31d8592306cce53467de",
    "board-starts/replay.py": "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be",
}
GAMES = ("drag", "aim")
ROLES = ("parent", "trial")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)


def previous(benchmarks, file):
    for name, pin in PINS.items():
        assert digest(benchmarks / name) == pin, name
    original = run_path(str(benchmarks / "opening-actions/play.py"))
    return original["previous"](benchmarks, file)


def template(benchmarks, trial, code):
    assert trial != PARENT
    prior = previous(benchmarks, "play.py")
    prior["previous"](benchmarks)  # Check the original camera recorder and referees.
    plan = read(benchmarks / "opening-actions/browser-freeze.json")
    writing = read(benchmarks / "number-instructions/independent.json")
    plan["cases"] = {name: plan["cases"][name] for name in GAMES}
    plan["kits"] = {name: plan["kits"][name] for name in GAMES}
    for name, case in plan["cases"].items():
        brief = writing[name][1]
        assert brief.keys() == {"controls", "description"} and all(brief.values())
        case.update(brief, example=2)
    plan.update(previous=PINS["opening-actions/browser-freeze.json"],
                writing=PINS["number-instructions/independent.json"], notebooks=dict(parent=PARENT, trial=trial),
                code=code, driver=digest(Path(__file__)), judge=digest(Path(__file__).with_name("compare.py")),
                replay=digest(Path(__file__).with_name("replay.py")))
    return plan


def registration(args, driver):
    assert digest(args.parent) == PARENT
    code = ["".join(cell["source"]) for cell in read(args.trial)["cells"] if cell["cell_type"] == "code"]
    plan = template(args.benchmarks, digest(args.trial), sha256(json.dumps(code).encode()).hexdigest())
    assert digest(args.runs / driver["PRACTICE"] / "practice_notebook.py") == plan["practice"]
    sources = driver["sources"](args.runs, args.state)
    for name in plan["cases"]:
        kit, _ = sources[name]
        files = {str(path.relative_to(kit)): digest(path) for path in kit.rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts}
        assert sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() == plan["kits"][name], name
    return plan


def check(lab, benchmarks):
    plan = read(lab / "browser-freeze.json")
    assert plan == template(benchmarks, plan["notebooks"]["trial"], plan["code"])
    return plan


def play_pairs(args, plan):
    pairs = args.lab / "pairs"
    pairs.mkdir(exist_ok=True)
    for name, case in plan["cases"].items():
        for role in case["order"]:
            label = f"{name}-{role}"
            if args.only and label not in args.only:
                continue
            if (pairs / label).exists():
                raise FileExistsError(pairs / label)
            command = [sys.executable, "-I", "-B", Path(__file__).resolve(), "record", args.runs, args.benchmarks,
                       args.parent, args.trial, args.lab, "--only", label, "--state", args.state]
            print("Playing", label, flush=True)
            with (pairs / (label + ".log")).open("x") as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
            print(label, read(pairs / label / "practice.json")["steps"], "decisions", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play", "record"))
    for field in ("runs", "benchmarks", "parent", "trial", "lab"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    cli.add_argument("--only", nargs="+", choices=[f"{n}-{r}" for n in GAMES for r in ROLES])
    cli.add_argument("--state", type=Path, help="Earlier practice archive, defaults to LAB's parent")
    args = cli.parse_args()
    if not __debug__:
        cli.error("The camera and notebook checks require assertions")
    args.state = (args.state or args.lab.parent).resolve()
    prior = previous(args.benchmarks, "play.py")
    _, driver = prior["previous"](args.benchmarks)
    plan = registration(args, driver)
    if args.command == "freeze":
        path = args.lab / "browser-freeze.json"
        save(path, plan)
        print(digest(path), plan["notebooks"])
    elif plan != check(args.lab, args.benchmarks):
        raise ValueError("Browser inputs differ from registration")
    elif args.command == "play":
        play_pairs(args, plan)
    else:
        label, = args.only
        prior["record"](args, driver, plan, *label.split("-"))
