"""Run the same warehouse with alternate instructions through the board-start recorder."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
BOARDS = "04908f312bf6eb930c9c48a4c87bc0b62ca1e907206d69a1ed4ec241a4a8351e"
BOOKS = {
    "parent": "34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa",
    "trial": "925a276dfa56866262261966720ffab6fee5cbf7d81fff25771e3a545979df10",
}
PILOT = "0a74de47d43b65f534b54419da38b63f971e3f30b15701a0f7b1cd7cababd88e"
SOURCES = {
    "goal": "rewritten-objectives/descriptions.json",
    "combined": "combined-briefs/independent.json",
    "numbers": "number-instructions/independent.json",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def versions(benchmarks, original):
    entries = dict(original={key: original[key] for key in ("controls", "description")})
    for prefix, file in SOURCES.items():
        for index, item in enumerate(read(benchmarks / file)["walk"], 1):
            if prefix == "goal":
                item = dict(controls=original["controls"], description=item)
            entries[f"{prefix}{index}"] = item
    assert len(entries) == 11
    for index, item in enumerate(read(HERE / "new.json"), 1):
        assert set(item) == {"controls", "description"} and all(item.values())
        assert item not in entries.values()
        entries[f"unseen{index}"] = item
    assert len(entries) == 15
    return entries


def inputs(args):
    base = args.benchmarks / "board-starts"
    assert digest(base / "freeze.json") == BOARDS
    plan = read(base / "freeze.json")
    assert digest(base / "play.py") == plan["source"]
    assert digest(base / "start.html") == plan["title"]
    runner = run_path(str(base / "play.py"))
    assert digest(args.benchmarks / runner["RECORDER"]) == plan["recorder"]
    assert digest(args.runs / runner["PRACTICE"] / "practice_notebook.py") == plan["practice"]
    assert {role: digest(getattr(args, role)) for role in BOOKS} == BOOKS
    assert digest(args.pilot) == PILOT
    return plan, runner


def freeze(args):
    plan, runner = inputs(args)
    original = plan.pop("cases")["walk"]
    source = args.runs / runner["CASES"]["walk"][0]
    sdk = args.runs / runner["SDK"]
    assert runner["fingerprint"](source / "assets") == original["assets"]
    assert digest(source / "games.json") == original["original"]
    assert not args.lab.exists()
    hashes = {path: digest(sdk / path) for path in ("gga/protocol.py", "kaggle_evaluation/core/relay.py")}
    plan.update(notebooks=BOOKS, pilot=PILOT, sdk=hashes, boards=BOARDS, driver=digest(Path(__file__)),
                grader=digest(HERE / "verify.py"), new=digest(HERE / "new.json"), cases={})
    with TemporaryDirectory(dir=args.lab.parent) as temporary:
        stage = Path(temporary) / "run"
        for index, (name, brief) in enumerate(versions(args.benchmarks, original).items()):
            kit = stage / "kits" / name
            game, viewport, config = runner["stage"](source, sdk, kit, original["key"])
            assert runner["fingerprint"](kit) == original["kit"]
            assert game == original["game"] and viewport == original["viewport"]
            assert not config["published"]
            if name != "original":
                path = kit / "games.json"
                registry = read(path)
                registry["games"][game].update(brief)
                path.write_text(json.dumps(registry, indent=2) + "\n")
            order = list(BOOKS) if index % 2 == 0 else list(reversed(BOOKS))
            plan["cases"][name] = dict(original, **brief, order=order, kit=runner["fingerprint"](kit))
        runner["save"](stage / "freeze.json", plan)
        stage.rename(args.lab)
    print(digest(args.lab / "freeze.json"))


def play(args):
    _, runner = inputs(args)
    path = args.lab / "freeze.json"
    assert digest(path) == args.freeze
    plan = read(path)
    assert digest(Path(__file__)) == plan["driver"] and digest(HERE / "verify.py") == plan["grader"]
    labels = {name + "-" + role for name in plan["cases"] for role in BOOKS}
    if args.only and not set(args.only) <= labels:
        raise ValueError("Unknown recording")
    runner["play"](args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play"))
    for name in ("runs", "benchmarks", "parent", "pilot", "trial", "lab"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("--only", nargs="+")
    cli.add_argument("--freeze")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if args.command == "freeze":
        freeze(args)
    else:
        play(args)
