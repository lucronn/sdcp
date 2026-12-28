"""Freeze three minefield layouts and run paired SDK games."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zlib import crc32


PARENT = "197b1914999e7a90d29b3bc59bdc038b62f7d917918ff3003c509b8301d1efcd"
SOURCE = Path("pictured-minefield-20261221/kit")
CASES = {
    "wide": ([900, 760], "Enter", 20, "2027-02-01", "visible-clues-a"),
    "narrow": ([375, 740], None, 20, "2027-02-11", "pennant-f"),
    "long": ([459, 773], None, 55, "2027-04-15", "tile-reuse-april-fifteen"),
}
SDK = Path("bar-redraw-20261227/rebuilt/selected/kit")
PRACTICE = Path("bar-redraw-20261227/trial/installed")
RECORDER = Path("unfamiliar-paddle/play.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fingerprint(folder):
    hashes = {str(p.relative_to(folder)): digest(p) for p in folder.rglob("*")
              if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts}
    return sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, record):
    with path.open("x") as output:
        print(json.dumps(record, indent=2, allow_nan=False), file=output)


def stage(source, sdk, kit, viewport, key, title):
    shutil.copytree(sdk, kit, ignore=shutil.ignore_patterns("assets", "games.json", "__pycache__", ".git"))
    shutil.copytree(source / "assets", kit / "assets")
    registry = read(source / "games.json")
    game, = registry["games"]
    config = registry["games"][game]
    if config["published"]:
        raise ValueError("Need a practice fixture with the game labels withheld")
    registry["default_viewport"] = viewport
    if key:
        with (kit / "assets" / config["entry"]).open("ab") as page:
            page.write(b"\n" + title.read_text().replace("START_KEY", key).encode("utf-8"))
        config["controls"] = f"Press {key} to start. " + config["controls"]
    save(kit / "games.json", registry)
    return game, config


def freeze(args):
    books = {"parent": digest(args.parent), "trial": digest(args.trial)}
    if books["parent"] != PARENT or books["trial"] == PARENT:
        raise ValueError("Wrong build pair")
    title = args.benchmarks / "board-starts/start.html"
    plan = dict(notebooks=books, recorder=digest(args.benchmarks / RECORDER),
                practice=digest(args.runs / PRACTICE / "practice_notebook.py"),
                source=digest(Path(__file__)), title=digest(title), cases={})
    for i, (case, (viewport, key, seconds, date, salt)) in enumerate(CASES.items()):
        kit = args.lab / "kits" / case
        source = args.runs / SOURCE
        game, config = stage(source, args.runs / SDK, kit, viewport, key, title)
        order = ["parent", "trial"] if i % 2 == 0 else ["trial", "parent"]
        plan["cases"][case] = dict(game=game, order=order, key=key, seconds=seconds, date=date, salt=salt,
                                   seed=crc32(f"{salt}:{game}".encode()), viewport=viewport,
                                   controls=config["controls"], description=config["description"],
                                   original=digest(source / "games.json"), assets=fingerprint(source / "assets"),
                                   kit=fingerprint(kit))
    save(args.lab / "freeze.json", plan)
    print(digest(args.lab / "freeze.json"), books)


def play(args):
    plan = read(args.lab / "freeze.json")
    recorder, project = args.benchmarks / RECORDER, args.runs / PRACTICE
    if (digest(recorder) != plan["recorder"] or digest(Path(__file__)) != plan["source"]
            or digest(project / "practice_notebook.py") != plan["practice"]):
        raise ValueError("Practice runner changed")
    pairs = args.lab / "pairs"
    pairs.mkdir(exist_ok=True)
    for name, case in plan["cases"].items():
        kit = args.lab / "kits" / name
        for role in case["order"]:
            label = f"{name}-{role}"
            if args.only and label not in args.only:
                continue
            notebook = getattr(args, role)
            if digest(notebook) != plan["notebooks"][role] or fingerprint(kit) != case["kit"]:
                raise ValueError("Frozen inputs changed")
            target = pairs / label
            if target.exists():
                raise FileExistsError(target)
            print("Playing", label, flush=True)
            command = [sys.executable, "-B", recorder, project, kit, notebook, target, case["game"],
                       "--minutes", str(case["seconds"] / 60), "--day", case["date"], "--seed-salt", case["salt"]]
            with (pairs / (label + ".log")).open("x") as log:
                subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
            practice = read(target / "practice.json")
            print(label, practice["steps"], practice["decision_grid"]["gaps"], flush=True)
            if (practice["seed"] != case["seed"] or practice["steps"] != case["seconds"] * 5 - 1
                    or any(practice[k] for k in ("dropped", "refused", "agent_errors"))):
                raise ValueError("Incomplete practice run " + label)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play"))
    for name in ("runs", "benchmarks", "parent", "trial", "lab"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--only", nargs="+", choices=[k + "-" + role for k in CASES for role in ("parent", "trial")])
    args = cli.parse_args()
    (freeze if args.command == "freeze" else play)(args)
