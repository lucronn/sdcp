"""Freeze and play two paired 30-second courses with the GGA practice recorder."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copytree, ignore_patterns
import subprocess
import sys
from zlib import crc32


PARENT = "9f93057de147c0662785ce2eb38093027513bd3a48feb458f14638a11c4604ff"
ARENA = Path(__file__).with_name("arena.html")
DATE = "2026-12-28"
SALT = "neighbors-1"
CASES = {
    "click": dict(cols=8, rows=8, left=144, top=24, pitch=44),
    "drag": dict(cols=7, rows=6, left=138, top=44, pitch=52),
}
THRESHOLDS = dict(minimum=12, gain=1, invalid=0, input_timeouts=0)
VIEWPORT = [640, 400]
RUNNER = "board-starts/play.py"
FILES = (RUNNER, "board-starts/compare.py", "board-starts/replay.py",
         "unfamiliar-paddle/camera_replay.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sources(benchmarks):
    return dict(source=digest(Path(__file__)), arena=digest(ARENA),
                judge=digest(Path(__file__).with_name("compare.py")),
                readers={name: digest(benchmarks / name) for name in FILES})


def layout(name):
    controls = {"click": "Click a tile, then click an adjacent tile to swap.",
                "drag": "Drag a tile onto an adjacent tile to swap."}
    return dict(entry="tiles/index.html", title="Line up", genre="puzzle", published=False,
                description="Swap adjacent tiles to make a horizontal or vertical line of 3 or more tiles of the same color.",
                controls=controls[name])


def freeze(args, runner, plan):
    if plan["notebooks"]["parent"] != PARENT or plan["notebooks"]["trial"] == PARENT:
        raise ValueError("Wrong notebook pair")
    cells = ["".join(c["source"]) for c in runner["read"](args.trial)["cells"] if c["cell_type"] == "code"]
    plan.update(code=sha256(json.dumps(cells).encode()).hexdigest(), thresholds=THRESHOLDS, cases={})
    for name, grid in CASES.items():
        kit = args.lab / "kits" / name
        copytree(args.runs / runner["SDK"], kit,
                 ignore=ignore_patterns("assets", "games.json", "__pycache__", ".git"))
        config = layout(name)
        entry = kit / "assets" / config["entry"]
        entry.parent.mkdir(parents=True)
        setting = dict(grid, drag=name == "drag")
        entry.write_text(ARENA.read_text().replace("GRID_SETTINGS", json.dumps(setting)))
        registry = dict(default_minutes=1, default_viewport=VIEWPORT, games={"tiles": config})
        runner["save"](kit / "games.json", registry)
        order = ["parent", "trial"] if name == "click" else ["trial", "parent"]
        plan["cases"][name] = dict(
            game="tiles", order=order, label="Click pair" if name == "click" else "Drag", grid=grid,
            description=config["description"], controls=config["controls"], viewport=VIEWPORT,
            seconds=30, date=DATE, salt=SALT, seed=crc32(f"{SALT}:tiles".encode()),
            kit=runner["fingerprint"](kit), assets=runner["fingerprint"](kit / "assets"))
    runner["save"](args.lab / "freeze.json", plan)
    print(digest(args.lab / "freeze.json"), plan["notebooks"])


def play(args, runner, sources):
    plan = runner["read"](args.lab / "freeze.json")
    if any(plan[key] != value for key, value in sources.items()) or plan["notebooks"]["parent"] != PARENT:
        raise ValueError("Different players, fixture or recorder")
    for name, case in plan["cases"].items():
        kit = args.lab / "kits" / name
        for role in case["order"]:
            label = name + "-" + role
            if args.only and label not in args.only:
                continue
            notebook = getattr(args, role)
            if digest(notebook) != plan["notebooks"][role] or runner["fingerprint"](kit) != case["kit"]:
                raise ValueError("Frozen inputs changed")
            print("Playing", label, flush=True)
            output = args.lab / "pairs" / label
            output.mkdir(parents=True)
            command = [sys.executable, "-B", args.benchmarks / runner["RECORDER"],
                       args.runs / runner["PRACTICE"], kit, notebook, output / "game", case["game"],
                       "--minutes", str(case["seconds"] / 60), "--day", case["date"], "--seed-salt", case["salt"]]
            with (output / "game.log").open("x") as log:
                subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
            practice = runner["read"](output / "game/practice.json")
            print(label, practice["steps"], practice["decision_grid"]["gaps"], flush=True)
            if (practice["seed"] != case["seed"] or practice["steps"] != case["seconds"] * 5 - 1
                    or any(practice[k] for k in ("dropped", "refused", "agent_errors"))
                    or runner["fingerprint"](kit) != case["kit"]):
                raise ValueError("Incomplete or changed practice run " + label)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play"))
    for field in ("lab", "runs", "benchmarks", "parent", "trial"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--only", nargs="+", choices=[k + "-" + r for k in CASES for r in ("parent", "trial")])
    args = cli.parse_args()
    runner = run_path(str(args.benchmarks / RUNNER))
    pins = dict(notebooks=dict(parent=digest(args.parent), trial=digest(args.trial)),
                recorder=digest(args.benchmarks / runner["RECORDER"]),
                practice=digest(args.runs / runner["PRACTICE"] / "practice_notebook.py"),
                **sources(args.benchmarks))
    (freeze if args.command == "freeze" else play)(args, runner, pins)
