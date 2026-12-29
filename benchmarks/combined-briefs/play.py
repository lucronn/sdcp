"""Move each original start sentence to the description at the organizer camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys


PARENT = "6df76b4427c2d61c353c86af0ab027373985820981fa918289edd5e19370ba4d"
PREVIOUS = "0232a2e655b62b35368efbacde75ce9a5827ba49e6f6c48e6d96c63bbbfb2f9e"
GRADER = "54a0d287636283a67aa4682400ef81958c5ab00215a767e7ed3f8b15cb824d9b"
ROLES = ("parent", "trial")
GAMES = ("memory", "flight", "drag", "aim")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, report):
    with path.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)


def previous(benchmarks):
    source = benchmarks / "rewritten-controls"
    assert digest(source / "freeze.json") == PREVIOUS
    old = read(source / "freeze.json")
    assert digest(source / "play.py") == old["driver"] and digest(source / "compare.py") == GRADER
    for path, pin in old["readers"].items():
        assert digest(benchmarks / path) == pin, path
    return old, run_path(str(source / "play.py"))


def move_start(case):
    """Use the original briefing, undoing the earlier paraphrase experiment."""
    result = case.copy()
    del result["index"]
    sentence, rest = case["original"].split(". ", 1)
    assert sentence.endswith(" to start") and rest
    result.update(original_description=case["description"], moved=sentence + ".",
                  description=case["description"] + " " + sentence + ".", controls=rest)
    return result


def template(old):
    return dict(previous=PREVIOUS, grader=GRADER, driver=digest(Path(__file__)),
                practice=old["practice"], readers=old["readers"], digits=old["digits"],
                cases={name: move_start(old["cases"][name]) for name in GAMES})


def check(lab, benchmarks):
    old, _ = previous(benchmarks)
    plan = read(lab / "browser-freeze.json")
    for field, expected in template(old).items():
        assert plan[field] == expected, field
    assert plan["notebooks"]["parent"] == PARENT != plan["notebooks"]["trial"]
    return plan


def registration(args, old, driver):
    plan = template(old)
    books = {role: digest(getattr(args, role)) for role in ROLES}
    assert books["parent"] == PARENT != books["trial"]
    code = ["".join(cell["source"]) for cell in read(args.trial)["cells"] if cell["cell_type"] == "code"]
    practice = args.runs / driver["PRACTICE"] / "practice_notebook.py"
    assert digest(practice) == plan["practice"]
    kits = {}
    for name, (kit, _) in driver["sources"](args.runs, args.state).items():
        assert digest(kit / "games.json") == plan["cases"][name]["registry"]
        files = {str(path.relative_to(kit)): digest(path) for path in kit.rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts}
        kits[name] = sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    plan.update(notebooks=books, code=sha256(json.dumps(code).encode()).hexdigest(), kits=kits)
    return plan


def record(args, driver, plan, name, role):
    kit, _ = driver["sources"](args.runs, args.state)[name]
    case = plan["cases"][name]
    folder = args.lab / "pairs" / f"{name}-{role}"

    def move(packet):
        info = packet["info"]
        assert info["controls"] == case["original"] and info["description"] == case["original_description"]
        assert [info["width"], info["height"]] == case["viewport"]
        return dict(packet, info=dict(info, controls=case["controls"], description=case["description"]))

    play = run_path(str(args.benchmarks / driver["RECORDER"]))["play"]
    play(args.runs / driver["PRACTICE"], kit, getattr(args, role), folder, case["game"],
         case["seconds"] / 60, case["date"], case["salt"], camera_filter=move)
    installed = folder / "notebook"
    practice = read(folder / "practice.json")
    assert read(installed / "listening.json")["notebook_sha256"] == practice["notebook_sha256"] == plan["notebooks"][role]
    assert practice["source_sha256"] == digest(installed / "agent.py")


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
            print("Playing", label, flush=True)
            command = [sys.executable, "-I", "-B", Path(__file__).resolve(), "record", args.runs, args.benchmarks,
                       args.parent, args.trial, args.lab, "--only", label, "--state", args.state]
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
        cli.error("The public checks require assertions")
    args.state = (args.state or args.lab.parent).resolve()
    old, driver = previous(args.benchmarks)
    plan = registration(args, old, driver)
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
        record(args, driver, plan, *label.split("-"))
