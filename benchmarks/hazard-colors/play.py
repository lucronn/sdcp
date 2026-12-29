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


PARENT = "228c9813d4d5242acec47e93385d03fdb653a2dc8b5785eeb11c1eabda2a8dbd"
ARENA = Path(__file__).with_name("arena.html")
DATE = "2026-12-28"
SALT = "prism397"
CASES = {
    "icon": dict(description="Hit the moving red targets. Avoid green targets.",
                 controls="Click to start. Left click to shoot. Ignore cyan targets."),
    "word": dict(description="Hit red targets. Avoid green and cyan targets.",
                 controls="Click Start to begin. Left click to shoot."),
}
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
    return dict(entry="aim/index.html", title="Moving targets", genre="arcade", published=False,
                **CASES[name])


def freeze(args, runner, plan):
    if plan["notebooks"]["parent"] != PARENT or plan["notebooks"]["trial"] == PARENT:
        raise ValueError("Wrong notebook pair")
    cells = ["".join(c["source"]) for c in runner["read"](args.trial)["cells"] if c["cell_type"] == "code"]
    plan.update(code=sha256(json.dumps(cells).encode()).hexdigest(), cases={})
    for name in CASES:
        kit = args.lab / "kits" / name
        copytree(args.runs / runner["SDK"], kit,
                 ignore=ignore_patterns("assets", "games.json", "__pycache__", ".git"))
        config = layout(name)
        entry = kit / "assets" / config["entry"]
        entry.parent.mkdir(parents=True)
        entry.write_text(ARENA.read_text().replace("MENU_WORD", json.dumps(name == "word")))
        registry = dict(default_minutes=1, default_viewport=VIEWPORT, games={"aim": config})
        runner["save"](kit / "games.json", registry)
        order = ["parent", "trial"] if name == "icon" else ["trial", "parent"]
        plan["cases"][name] = dict(
            game="aim", order=order, label="Start" if name == "word" else "Play icon",
            description=config["description"], controls=config["controls"], viewport=VIEWPORT,
            seconds=30, date=DATE, salt=SALT, seed=crc32(f"{SALT}:aim".encode()),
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
