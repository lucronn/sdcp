"""Record the registered ring games with a fresh organizer and notebook per attempt."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
from zlib import crc32


PARENT = "912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f"
PRACTICE = "bar-redraw-20261227/trial/installed"
RECORDER = "unfamiliar-paddle/play.py"
CAMERA = "unfamiliar-paddle/camera_replay.py"
SCORE = "ring-stacking/requested-count/score.py"
CLOCK = "board-starts/compare.py"
SDK = "submission-output/public-roster/hosted-linux/inputs.json"
READERS = (RECORDER, CAMERA, SCORE, CLOCK, SDK, "ring-stacking/verify.py", "ring-stacking/stage.py")
CASES = {"default": (0, ["parent", "trial"]), "five": (2, ["trial", "parent"])}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, data):
    with path.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)


def check_sdk(benchmarks, kit):
    for name, expected in read(benchmarks / SDK)["files"].items():
        if name.startswith(("gga/", "kaggle_evaluation/")) and digest(kit / name) != expected:
            raise ValueError(f"Organizer file changed: {name}")


def plan(lab, benchmarks):
    registration = lab / "registration.json"
    pins = read(registration)
    books = {role: pins[role] for role in ("parent", "trial")}
    if (books["parent"] != PARENT or books["trial"] == PARENT
            or not re.fullmatch("[a-f0-9]{64}", books["trial"])):
        raise ValueError("Expected the registered parent and a distinct frozen trial")
    descriptions = benchmarks / "rewritten-objectives/descriptions.json"
    specs = benchmarks / "ring-stacking/brief/cases.json"
    if (digest(descriptions) != "1604055ce610fbb9a65fa2452e855de7aee2f0331c1c101d47703cf7907dc380"
            or digest(specs) != "df23707dc16b506eba14b0f57cca30208792c7fdc11a0e53dd0b7c85e9f555e8"):
        raise ValueError("Changed development descriptions or original ring settings")
    stage = run_path(str(benchmarks / "ring-stacking/stage.py"))
    rules = read(descriptions)["ring"]
    originals = read(specs)
    cases = {}
    for name, (index, order) in CASES.items():
        case = originals[name]
        cases[name] = dict(case, game="board", index=index, order=order, date=case["day"],
                           seed=crc32((case["salt"] + ":board").encode()), controls=stage["CONTROLS"],
                           original=case["setup"] + " " + stage["GOAL"],
                           description=case["setup"] + " " + rules[index])
    return dict(registration=digest(registration), notebooks=books, cases=cases,
                driver=digest(Path(__file__)), readers={name: digest(benchmarks / name) for name in READERS})


def record(args, name, role, case, notebook):
    reader = args.runs / PRACTICE
    kit = args.runs / "ring-brief-20261227/mac" / ("kit-" + name)
    check_sdk(args.benchmarks, kit)
    if digest(reader / "practice_notebook.py") != "9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8":
        raise ValueError("Changed notebook launcher")

    def rephrase(packet):
        info = packet["info"]
        if (info["description"] != case["original"] or info["controls"] != case["controls"]
                or [info["width"], info["height"]] != case["viewport"]):
            raise ValueError("Unexpected original instructions or viewport")
        return dict(packet, info=dict(info, description=case["description"]))

    folder = args.lab / "pairs" / f"{name}-{role}"
    play = run_path(str(args.benchmarks / RECORDER))["play"]
    play(reader, kit, getattr(args, role), folder, case["game"], case["seconds"] / 60,
         case["day"], case["salt"], camera_filter=rephrase)
    practice = read(folder / "practice.json")
    installed = folder / "notebook"
    if (read(installed / "listening.json")["notebook_sha256"] != notebook
            or practice["notebook_sha256"] != notebook or practice["source_sha256"] != digest(installed / "agent.py")):
        raise ValueError("Installed participant differs from the registered notebook")


def main():
    cli = ArgumentParser(description=__doc__)
    fields = ("lab", "benchmarks", "runs", "parent", "trial")
    for field in fields:
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    labels = {f"{name}-{role}": (name, role) for name, (_, order) in CASES.items() for role in order}
    cli.add_argument("--only", nargs="+", choices=labels)
    cli.add_argument("--record", choices=labels, help="Single child process")
    args = cli.parse_args()
    frozen = plan(args.lab, args.benchmarks)
    for role, pin in frozen["notebooks"].items():
        if digest(getattr(args, role)) != pin:
            raise ValueError(f"Unregistered {role} notebook")
    manifest = args.lab / "browser.json"
    if not manifest.exists() and not args.record:
        save(manifest, frozen)
    if read(manifest) != frozen:
        raise ValueError("Browser plan changed")
    if args.record:
        name, role = labels[args.record]
        return record(args, name, role, frozen["cases"][name], frozen["notebooks"][role])
    pairs = args.lab / "pairs"
    pairs.mkdir(exist_ok=True)
    for label in labels:
        if args.only and label not in args.only:
            continue
        if (pairs / label).exists():
            raise FileExistsError(pairs / label)
        command = [sys.executable, "-B", Path(__file__).resolve(), *(getattr(args, f) for f in fields),
                   "--record", label]
        print("Playing", label, flush=True)
        with (pairs / (label + ".log")).open("x") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        print(label, read(pairs / label / "practice.json")["steps"], "decisions", flush=True)


if __name__ == "__main__":
    main()
