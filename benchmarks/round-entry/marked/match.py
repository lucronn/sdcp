"""Register, play and score the 45-second comparison using the same SDK recorder."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROLES = ("reference", "trial")


def plan(args, driver, frozen):
    digest = driver["digest"]
    assert all(frozen[k] == v for k, v in driver["inputs"](args.benchmarks, args.kit).items())
    assert digest(args.lab / "controls.json") == frozen["controls"]
    code = ("exercise.py", "match.py", "positions.py", "test_marked.py", "whole.py")
    return dict(registration=digest(args.lab / "registration.json"),
                case=dict(frozen["cases"]["discs"], seconds=45),
                books={role: frozen["books"][role] for role in ROLES},
                checks={file: digest(HERE / file) for file in code},
                rules=digest(args.benchmarks / "disc-placement/assess.py"),
                positions=dict(seed="issue 399 registration comment ID", cases=24, each_side=12,
                               minimum=20, minimum_gain=12, adverse=96, false_clicks=0),
                short=dict(minimum=41, regressions=0),
                match=dict(minimum_added=12, terminal=True, first_difference=232, deadline_ms=200))


def play(args, driver, frozen, case):
    digest, read = driver["digest"], driver["read"]
    role, book = args.role, args.book
    pin = frozen["books"][role]
    assert digest(book) == pin
    assert digest(args.source / "practice_notebook.py") == frozen["practice"]
    output = args.full / "pairs" / ("discs-" + role)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    recorder = run_path(str(args.benchmarks / driver["RECORDER"]))["play"]
    with TemporaryDirectory() as scratch:
        kit = Path(scratch) / "kit"
        driver["staged_kit"](args.kit, kit, case)
        recorder(args.source, kit, book, output, "discs", case["seconds"] / 60, case["date"], case["salt"])
    installed = output / "notebook"
    assert read(installed / "listening.json")["notebook_sha256"] == pin
    assert all(digest(installed / file) == expected for file, expected in frozen["agents"][role].items())
    assert read(output / "practice.json")["notebook_sha256"] == pin


def grade(args, driver, frozen, case):
    referee = run_path(str(args.lab / "grade.py"))
    tools = referee["readers"](args.benchmarks, args.kit)
    cards, pictures, replies = {}, {}, {}
    for role in ROLES:
        folder = args.full / "pairs" / ("discs-" + role)
        notebook = frozen["books"][role]
        agent = frozen["agents"][role]["agent.py"]
        cards[role], pictures[role], replies[role] = referee["measure"](folder, case, notebook, agent, tools)
    assert len({c["browser"] for c in cards.values()}) == 1
    assert all(c["steps"] == 224 and c["pictures"] == 896 and c["receipts"] == 223 for c in cards.values())
    actions = zip(replies["reference"], replies["trial"], strict=True)
    first = next((4 * i for i, (a, b) in enumerate(actions, 1) if a != b), None)
    prefix = first or len(pictures["reference"])
    assert pictures["reference"][:prefix] == pictures["trial"][:prefix]
    result = dict(plan=args.pin, case=case, players=cards, first_difference=first, matched_pictures=prefix)
    assess = run_path(str(HERE / "whole.py"))["assess"]
    result["boards"] = assess(args.full, args.benchmarks, result)
    driver["save"](args.full / "results.json", result)
    for role, board in result["boards"].items():
        print(role, {k: v for k, v in board.items() if k != "history"})


def run(args):
    driver = run_path(str(args.lab / "circuit.py"))
    frozen = driver["read"](args.lab / "registration.json")
    design = plan(args, driver, frozen)
    file = args.full / "plan.json"
    if args.command == "plan":
        args.full.mkdir(parents=True, exist_ok=True)
        driver["save"](file, design)
        print(driver["digest"](file))
        return
    assert args.pin == driver["digest"](file) and driver["read"](file) == design
    if args.command == "play":
        play(args, driver, frozen, design["case"])
    else:
        grade(args, driver, frozen, design["case"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=["plan", "play", "grade"])
    for key in ("lab", "benchmarks", "kit", "full"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("--source", type=lambda p: Path(p).resolve())
    cli.add_argument("--role", choices=ROLES)
    cli.add_argument("--book", type=lambda p: Path(p).resolve())
    cli.add_argument("--pin")
    entry = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if entry.command == "play" and not (entry.source and entry.book and entry.role):
        cli.error("Supply --source, --book and --role")
    run(entry)
