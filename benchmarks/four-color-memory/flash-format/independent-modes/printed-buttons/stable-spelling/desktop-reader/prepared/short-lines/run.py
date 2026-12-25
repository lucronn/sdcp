"""Run and score the registered memory game through the unmodified organizer."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import platform
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
OPTICS = HERE.parents[1]
sys.path.insert(0, str(OPTICS))
import contest_check
from contest_check import games


def builds():
    return {role: games.read(study / "candidate.json")
            for role, study in (("previous", HERE.parent), ("trial", HERE))}


def play(root, kit, previous, trial, output, case=None, offline=None, trial_first=False):
    fixtures = dict(reversed(contest_check.CASES.items())) if trial_first else contest_check.CASES
    games.run(root, kit, previous, trial, offline, only=case, fixtures=fixtures,
              builds=builds(), prepare_board=contest_check.typography)
    games.score(root, output, only=case, fixtures=contest_check.CASES, builds=builds(),
                headings=games.read(OPTICS / "headings.json"))


def hosted(mode, root):
    evidence = root / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    previous, trial = root / "previous", root / "trial"
    kit = previous / "kit"
    prepare = games.BENCH / "submission-output/public-roster/hosted-linux/prepare.py"
    run_path(str(prepare))["stage"](previous, notebook_release=games.read(HERE.parent / "release.json"),
                                     keep_source_archive=True)
    build = run_path(str(HERE / "build.py"))["build"]
    identity = build(previous / "practice-source.tar.gz", kit, trial)
    if identity != games.read(HERE / "package.json"):
        raise ValueError("The Ubuntu build differs from the frozen package")
    if mode == "stock":
        check = run_path(str(games.REFERENCE / "qualify.py"))["standard"]
        check("ubuntu", root / "stock", kit, trial, evidence, study=HERE, reference=games.SELECTED)
    elif mode == "readings":
        compare = run_path(str(HERE / "measure.py"))["compare"]
        compare(previous, trial, kit, evidence / "readings.json")
    else:
        case = "serif" if mode.startswith("repeat-") else mode
        trial_first = mode in {"repeat-a","repeat-c"}
        cpu = Path("/proc/cpuinfo").read_text().splitlines()
        model = next(line.partition(":")[2].strip() for line in cpu if line.startswith("model name"))
        machine = dict(system=platform.platform(), cpu=model, allowed_cpus=len(os.sched_getaffinity(0)),
                       run=os.environ.get("GITHUB_RUN_ID"), mode=mode,
                       order=(["trial","previous"] if trial_first or mode=="serif-duplicate" else ["previous","trial"]))
        (evidence / "machine.json").write_text(json.dumps(machine,indent=2)+"\n")
        play(root / "games", kit, previous, trial, evidence / "games.json", case=case, trial_first=trial_first)
        print(contest_check.pack(root / "games", evidence / (mode + ".tar.gz"), [case]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    local = sub.add_parser("play")
    for arg in ("root", "kit", "previous", "trial", "output"):
        local.add_argument(arg, type=Path)
    local.add_argument("--offline", type=Path)
    native = sub.add_parser("hosted")
    native.add_argument("mode", choices=["stock","readings","repeat-a","repeat-b","repeat-c", *contest_check.CASES])
    native.add_argument("root", type=Path)
    args = cli.parse_args()
    if args.command == "play":
        play(*(getattr(args, k).resolve() for k in ("root","kit","previous","trial","output")), offline=args.offline)
    else:
        hosted(args.mode, args.root.resolve())
