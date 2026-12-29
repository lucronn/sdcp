"""Freeze and play four pairs with a removable, labelled start button."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
from zlib import crc32


PARENT = "912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f"
BUTTONS = {
    "walk": ("Play", 336, 300, "park all 7 crates"),
    "columns": ("Start", 780, 340, "at least 4 legal drops"),
    "field": ("Start", 315, 494, "at least 60 safe squares"),
    "discs": ("Play", 585, 533, "black win"),
}
TITLE = Path(__file__).with_name("start.html")


def stage(source, sdk, kit, label, x, y, runner):
    shutil.copytree(sdk, kit, ignore=shutil.ignore_patterns("assets", "games.json", "__pycache__", ".git"))
    shutil.copytree(source / "assets", kit / "assets")
    registry = runner["read"](source / "games.json")
    (game, config), = registry["games"].items()
    width, height = registry["default_viewport"]
    if config["published"] or not (120 <= x <= width - 120 and 40 <= y <= height - 40):
        raise ValueError("Expected an anonymous game with the entire button in view")
    title = TITLE.read_text().replace("BUTTON_LABEL", label)
    title = title.replace("BUTTON_LEFT", str(x - 120)).replace("BUTTON_TOP", str(y - 40))
    with (kit / "assets" / config["entry"]).open("ab") as page:
        page.write(b"\n" + title.encode())
    prefix = "Click Play to start. " if label == "Play" else "Click Start to begin. "
    config["controls"] = prefix + config["controls"]
    runner["save"](kit / "games.json", registry)
    return game, [width, height], config


def freeze(args, runner, sources):
    digest, fingerprint = runner["digest"], runner["fingerprint"]
    books = {"parent": digest(args.parent), "trial": digest(args.trial)}
    if books["parent"] != PARENT or books["trial"] == PARENT:
        raise ValueError("Wrong build pair")
    cells = ["".join(c["source"]) for c in runner["read"](args.trial)["cells"] if c["cell_type"] == "code"]
    plan = dict(notebooks=books, code=sha256(json.dumps(cells).encode()).hexdigest(),
                recorder=digest(args.benchmarks / runner["RECORDER"]),
                practice=digest(args.runs / runner["PRACTICE"] / "practice_notebook.py"),
                cases={}, **sources)
    for i, (name, (label, x, y, goal)) in enumerate(BUTTONS.items()):
        path, _, seconds, date, salt = runner["CASES"][name]
        source, kit = args.runs / path, args.lab / "kits" / name
        game, viewport, config = stage(source, args.runs / runner["SDK"], kit, label, x, y, runner)
        order = ["parent", "trial"] if i % 2 == 0 else ["trial", "parent"]
        plan["cases"][name] = dict(game=game, order=order, label=label, center=[x, y], goal=goal,
                                   seconds=seconds, date=date, salt=salt, seed=crc32(f"{salt}:{game}".encode()),
                                   viewport=viewport, controls=config["controls"], description=config["description"],
                                   original=digest(source / "games.json"), assets=fingerprint(source / "assets"),
                                   kit=fingerprint(kit))
    runner["save"](args.lab / "freeze.json", plan)
    print(digest(args.lab / "freeze.json"), books)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play"))
    for field in ("runs", "benchmarks", "parent", "trial", "lab"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--only", nargs="+", choices=[k + "-" + role for k in BUTTONS for role in ("parent", "trial")])
    args = cli.parse_args()
    base = args.benchmarks / "board-starts/play.py"
    runner = run_path(str(base))
    digest = runner["digest"]
    sources = dict(source=digest(base), buttons=digest(Path(__file__)), title=digest(TITLE))
    if args.command == "freeze":
        freeze(args, runner, sources)
    else:
        plan = runner["read"](args.lab / "freeze.json")
        if any(plan[key] != value for key, value in sources.items()) or plan["notebooks"]["parent"] != PARENT:
            raise ValueError("Frozen runner or parent changed")
        runner["play"](args)
