"""Freeze the four practice cameras and run each notebook in a fresh process."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from zlib import crc32


PARENT = "599463f3dbf8506d9b9dddd53c83e15a2fb3185e393e2247e69a3636abdb7b26"
ROLES = ("parent", "trial")
PRACTICE = "bar-redraw-20261227/trial/installed"
RECORDER = "unfamiliar-paddle/play.py"
FLIGHT = "flapping-gaps/painted-course"
RESTART = FLIGHT + "/documented-start/launch-response/established-actor/pictured-restart"
MEMORY = "four-color-memory/visible-click-response/contest-selection"
MODES = "four-color-memory/flash-format/independent-modes"
READERS = (
    RECORDER, "unfamiliar-paddle/camera_replay.py", "board-starts/compare.py",
    "early-flight/live.py", RESTART + "/report.py", FLIGHT + "/audit.py",
    FLIGHT + "/counter.py", FLIGHT + "/counter-examples.json",
    "pointer-openings/play_openings.py", "directed-drags/play_drops.py",
    MEMORY + "/fresh.py", MODES + "/audit_camera.py", MODES + "/stage.py",
    "four-color-memory/one-new-light/score.py",
    MODES + "/printed-buttons/first-turn/pad-surfaces/compare.py",
    "four-color-memory/visible-click-response/headings.json",
    "four-color-memory/four-sampled-colors/headings.json",
    *(MODES + suffix + "/headings.json" for suffix in (
        "", "/printed-buttons", "/printed-buttons/first-turn", "/printed-buttons/first-turn/pad-surfaces")),
)
TARGETS = {"memory": 6, "flight": 5, "drag": 8, "aim": 12}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, report):
    with path.open("x") as stream:
        print(json.dumps(report, indent=2, allow_nan=False), file=stream)


def sources(runs, state):
    memory = runs / "contest-memory-selection-20261225/mac-games"
    flight = runs / "painted-flight-20310401/launch-response/established-actor/pictured-restart"
    drag = state / "kaggle-openings-20261228/after/drop"
    aim = state / "kaggle-exclusions-20261228/after"
    return {
        "memory": (memory / "kit-hard", memory / "hard-trial"),
        "flight": (flight / "moving-scorecard/mac/kit-july14",
                   state / "kaggle-early_flight-20261228/pairs/b-trial"),
        "drag": (drag / "kit", drag / "game"),
        "aim": (aim / "kit", aim / "game"),
    }


def calibration(runs, benchmarks):
    """Retain only the ten binary digit masks from the published calibration JPEGs."""
    import numpy as np

    sys.path.insert(0, str(benchmarks / FLIGHT))
    reader = run_path(str(benchmarks / FLIGHT / "audit.py"))
    masks = reader["templates"](runs / "painted-flight-20310401")
    return {str(n): np.packbits(masks[n]).tobytes().hex() for n in range(10)}


def case_for(name, kit, original, selection):
    practice = read(original / "practice.json")
    packet = read(original / "pictures.json")[0]
    info = packet["info"]
    game, salt = practice["game"], practice["practice_seed_salt"]
    seconds = 45 if name == "flight" else 30
    if practice["seed"] != crc32(f"{salt}:{game}".encode()) or practice["game_s"] != seconds:
        raise ValueError(f"Unexpected reference game for {name}")
    index, controls = selection["index"], selection["controls"]
    if (type(index) is not int or not 0 <= index < 6 or not isinstance(controls, str)
            or not controls.strip() or controls == info["controls"]):
        raise ValueError(f"Expected one rephrased control for {name}")
    order = ROLES if list(TARGETS).index(name) % 2 == 0 else ROLES[::-1]
    return dict(game=game, index=index, controls=controls, original=info["controls"],
                description=info["description"], viewport=[info["width"], info["height"]],
                seed=practice["seed"], seconds=seconds, date=practice["practice_date"], salt=salt,
                order=list(order), target=TARGETS[name], registry=digest(kit / "games.json"),
                camera=digest(original / "pictures.json"))


def registration(args):
    books = {role: digest(getattr(args, role)) for role in ROLES}
    if books["parent"] != PARENT or books["trial"] == PARENT:
        raise ValueError("Expected the issue 373 player and a distinct candidate")
    selected = read(args.lab / "browser.json")
    if selected.keys() != TARGETS.keys():
        raise ValueError("Expected four registered control strings")
    cases = {name: case_for(name, kit, original, selected[name])
             for name, (kit, original) in sources(args.runs, args.lab.parent).items()}
    return dict(notebooks=books, cases=cases, selection=digest(args.lab / "browser.json"),
                driver=digest(Path(__file__)), practice=digest(args.runs / PRACTICE / "practice_notebook.py"),
                readers={path: digest(args.benchmarks / path) for path in READERS},
                digits=calibration(args.runs, args.benchmarks))


def check(lab, benchmarks):
    plan = read(lab / "freeze.json")
    selected = read(lab / "browser.json")
    if (plan["driver"] != digest(Path(__file__)) or plan["selection"] != digest(lab / "browser.json")
            or plan["readers"] != {path: digest(benchmarks / path) for path in READERS}
            or plan["notebooks"]["parent"] != PARENT or plan["notebooks"]["trial"] == PARENT
            or plan["cases"].keys() != TARGETS.keys() or selected.keys() != TARGETS.keys()):
        raise ValueError("Source, selection or reader differs from registration")
    for name, case in plan["cases"].items():
        if (case["target"] != TARGETS[name] or case["controls"] == case["original"]
                or any(selected[name][key] != case[key] for key in ("controls", "index"))):
            raise ValueError(f"Changed registration for {name}")
    return plan


def record(args, plan, name, role):
    kit, _ = sources(args.runs, args.lab.parent)[name]
    case = plan["cases"][name]
    book = getattr(args, role)
    folder = args.lab / "pairs" / f"{name}-{role}"
    notebook = plan["notebooks"][role]

    def rephrase(packet):
        info = packet["info"]
        if (info["controls"] != case["original"] or info["description"] != case["description"]
                or [info["width"], info["height"]] != case["viewport"]):
            raise ValueError("Unexpected original request")
        return dict(packet, info=dict(info, controls=case["controls"]))

    play = run_path(str(args.benchmarks / RECORDER))["play"]
    play(args.runs / PRACTICE, kit, book, folder, case["game"], case["seconds"] / 60,
         case["date"], case["salt"], camera_filter=rephrase)
    practice = read(folder / "practice.json")
    installed = folder / "notebook"
    if (read(installed / "listening.json")["notebook_sha256"] != notebook
            or practice["notebook_sha256"] != notebook or practice["source_sha256"] != digest(installed / "agent.py")):
        raise ValueError("Installed notebook differs from the frozen player")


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
            command = [sys.executable, "-B", Path(__file__).resolve(), "record", args.runs, args.benchmarks,
                       args.parent, args.trial, args.lab, "--only", label]
            with (pairs / (label + ".log")).open("x") as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
            practice = read(pairs / label / "practice.json")
            print(label, practice["steps"], "decisions", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("freeze", "play", "record"))
    for field in ("runs", "benchmarks", "parent", "trial", "lab"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--only", nargs="+", choices=[f"{n}-{r}" for n in TARGETS for r in ROLES])
    args = cli.parse_args()
    plan = registration(args)
    if args.command == "freeze":
        save(args.lab / "freeze.json", plan)
        print(digest(args.lab / "freeze.json"), plan["notebooks"])
    elif plan != check(args.lab, args.benchmarks):
        raise ValueError("Practice inputs changed")
    elif args.command == "play":
        play_pairs(args, plan)
    else:
        label, = args.only
        name, role = label.split("-")
        record(args, plan, name, role)
