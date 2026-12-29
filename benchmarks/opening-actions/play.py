"""Run the four #383 browser pairs with the selected previously missed introductions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys


PARENT = "d7a1b12d8bd3e7e3bc58725463419c323e63ae9aeafc5c541d06d4921c463114"
PINS = {
    "browser-freeze.json": "b9fc2b910e3c0b88156d7e6e19143b1493817678ba079841de3469cc3feff64b",
    "independent.json": "8af84e3cfd9c34679056d039e71a2bba74fbc626850c848d9dd465e55b975505",
    "play.py": "7e99be1ffa54bb2ab580a3625cdbd49908a03fc5d94befbd0b7cd1be3873c3eb",
    "compare.py": "d12b5408f25e73c51cbc004a29922ac8395bd6595846a7f0f722f4e6f5bf864d",
    "replay.py": "c82dd42b7e16db4b15cc143da5d94d40fde91954be9e98fdaa2782cdb59bc3de",
    "film.py": "5fffe4ac4e1850591414df2b0f2f562e83a1eec2411619607411fdbeb0f5c248",
}
BRIEFS = {"memory": 1, "flight": 1, "drag": 2, "aim": 1}
ROLES = ("parent", "trial")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def previous(benchmarks, file):
    root = benchmarks / "combined-briefs"
    for name, pin in PINS.items():
        assert digest(root / name) == pin, name
    return run_path(str(root / file))


def template(benchmarks, trial, code):
    """Keep the original camera filter, assets and outcomes. Substitute both text fields."""
    source = benchmarks / "combined-briefs"
    prior = previous(benchmarks, "play.py")
    plan = prior["check"](source, benchmarks)
    assert plan["notebooks"]["trial"] == PARENT != trial
    writing = prior["read"](source / "independent.json")
    for name, number in BRIEFS.items():
        brief = writing[name][number - 1]
        assert brief.keys() == {"controls", "description"} and all(brief.values())
        case = plan["cases"][name]
        del case["moved"]
        case.update(brief, example=number)
    plan.update(previous=PINS["browser-freeze.json"], writing=PINS["independent.json"],
                notebooks=dict(parent=PARENT, trial=trial), code=code, driver=digest(Path(__file__)),
                judge=digest(Path(__file__).with_name("compare.py")),
                replay=digest(Path(__file__).with_name("replay.py")))
    return plan


def check(lab, benchmarks):
    plan = json.loads((lab / "browser-freeze.json").read_bytes())
    assert plan == template(benchmarks, plan["notebooks"]["trial"], plan["code"])
    return plan


def registration(args, driver):
    assert digest(args.parent) == PARENT
    cells = json.loads(args.trial.read_bytes())["cells"]
    code = ["".join(cell["source"]) for cell in cells if cell["cell_type"] == "code"]
    plan = template(args.benchmarks, digest(args.trial), sha256(json.dumps(code).encode()).hexdigest())
    assert digest(args.runs / driver["PRACTICE"] / "practice_notebook.py") == plan["practice"]
    for name, (kit, _) in driver["sources"](args.runs, args.state).items():
        files = {str(path.relative_to(kit)): digest(path) for path in kit.rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts}
        assert sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() == plan["kits"][name], name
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
            # A fresh process per game keeps the SDK camera wrapper local to one episode.
            command = [sys.executable, "-I", "-B", Path(__file__).resolve(), "record", args.runs, args.benchmarks,
                       args.parent, args.trial, args.lab, "--only", label, "--state", args.state]
            print("Playing", label, flush=True)
            with (pairs / (label + ".log")).open("x") as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
            game = json.loads((pairs / label / "practice.json").read_bytes())
            print(label, game["steps"], "decisions", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play", "record"))
    for field in ("runs", "benchmarks", "parent", "trial", "lab"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    cli.add_argument("--only", nargs="+", choices=[f"{n}-{r}" for n in BRIEFS for r in ROLES])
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
        prior["save"](path, plan)
        print(digest(path), plan["notebooks"])
    elif plan != check(args.lab, args.benchmarks):
        raise ValueError("Browser inputs differ from registration")
    elif args.command == "play":
        play_pairs(args, plan)
    else:
        label, = args.only
        prior["record"](args, driver, plan, *label.split("-"))
