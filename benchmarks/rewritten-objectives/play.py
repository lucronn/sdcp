"""Run the board-start pairs with only the organizer's objective reworded."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


PARENT = "54c8672caa5419f038d5e2ef8ccc1e2b948b469c66ed79ab61b4be2705c8c08c"
BOARDS = "04908f312bf6eb930c9c48a4c87bc0b62ca1e907206d69a1ed4ec241a4a8351e"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def boards(benchmarks):
    source = benchmarks / "board-starts"
    if digest(source / "freeze.json") != BOARDS:
        raise ValueError("Different board registration")
    plan = json.loads((source / "freeze.json").read_bytes())
    if digest(source / "play.py") != plan["source"] or digest(source / "start.html") != plan["title"]:
        raise ValueError("Different board runner or start screen")
    return plan, run_path(str(source / "play.py"))


def registration(lab, benchmarks, books):
    plan, runner = boards(benchmarks)
    if set(books) != {"parent", "trial"} or books["parent"] != PARENT or books["trial"] == PARENT:
        raise ValueError("Wrong notebook pair")
    path = lab / "browser.json"
    selected = runner["read"](path)
    if set(selected) != set(plan["cases"]):
        raise ValueError("Expected all four boards")
    plan.update(notebooks=books, driver=digest(Path(__file__)), selection=digest(path), boards=BOARDS)
    for name, case in plan["cases"].items():
        index, description = selected[name]["index"], selected[name]["description"]
        if (type(index) is not int or not 0 <= index < 6 or not isinstance(description, str)
                or not description.strip() or description == case["description"]):
            raise ValueError(f"Missing reworded objective for {name}")
        case.update(index=index, description=description, original_kit=case.pop("kit"))
    return plan, runner


def freeze(args):
    books = {role: digest(getattr(args, role)) for role in ("parent", "trial")}
    plan, runner = registration(args.lab, args.benchmarks, books)
    for name, case in plan["cases"].items():
        source = args.runs / runner["CASES"][name][0]
        kit = args.lab / "kits" / name
        runner["stage"](source, args.runs / runner["SDK"], kit, case["key"])
        if runner["fingerprint"](kit) != case["original_kit"]:
            raise ValueError(f"Different starting kit for {name}")
        path = kit / "games.json"
        registry = runner["read"](path)
        registry["games"][case["game"]]["description"] = case["description"]
        path.write_text(json.dumps(registry, indent=2, allow_nan=False) + "\n")
        case["kit"] = runner["fingerprint"](kit)
    runner["save"](args.lab / "freeze.json", plan)
    print(digest(args.lab / "freeze.json"), books)


def check(lab, benchmarks):
    frozen = json.loads((lab / "freeze.json").read_bytes())
    expected, runner = registration(lab, benchmarks, frozen["notebooks"])
    for name, case in expected["cases"].items():
        case["kit"] = frozen["cases"][name]["kit"]
    if frozen != expected:
        raise ValueError("Experiment differs from registration")
    return frozen, runner


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play"))
    for field in ("runs", "benchmarks", "parent", "trial", "lab"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--only", nargs="+", choices=[name + "-" + role
                     for name in ("walk", "columns", "field", "discs") for role in ("parent", "trial")])
    args = cli.parse_args()
    if args.command == "freeze":
        freeze(args)
    else:
        _, driver = check(args.lab, args.benchmarks)
        driver["play"](args)
