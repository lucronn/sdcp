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


def builds(study=HERE):
    return {role: games.read(path / "candidate.json")
            for role, path in (("previous", study.parent), ("trial", study))}


def play(root, kit, previous, trial, output, case=None, offline=None, trial_first=False, study=HERE):
    fixtures = dict(reversed(contest_check.CASES.items())) if trial_first else contest_check.CASES
    games.run(root, kit, previous, trial, offline, only=case, fixtures=fixtures,
              builds=builds(study), prepare_board=contest_check.typography)
    games.score(root, output, only=case, fixtures=contest_check.CASES, builds=builds(study),
                headings=games.read(OPTICS / "headings.json"), kit=kit)


def hosted(mode, root, study=HERE):
    evidence = root / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    previous, trial = root / "previous", root / "trial"
    kit = previous / "kit"
    prepare = games.BENCH / "submission-output/public-roster/hosted-linux/prepare.py"
    run_path(str(prepare))["stage"](previous, notebook_release=games.read(study.parent / "release.json"),
                                     keep_source_archive=True)
    build = run_path(str(study / "build.py"))["build"]
    identity = build(previous / "practice-source.tar.gz", kit, trial)
    if identity != games.read(study / "package.json"):
        raise ValueError("The Ubuntu build differs from the frozen package")
    if mode == "stock":
        check = run_path(str(games.REFERENCE / "qualify.py"))["standard"]
        check("ubuntu", root / "stock", kit, trial, evidence, study=study, reference=games.SELECTED)
    elif mode == "readings":
        compare = run_path(str(study / "measure.py"))["compare"]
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
        play(root / "games", kit, previous, trial, evidence / "games.json", case=case, trial_first=trial_first, study=study)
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
    for command in (local,native):
        versions = command.add_mutually_exclusive_group()
        versions.add_argument("--paired-views", action="store_true")
        versions.add_argument("--label-regions", action="store_true")
    args = cli.parse_args()
    study = HERE / "paired-views" if args.paired_views else HERE
    if args.label_regions:
        study = HERE / "paired-views/label-regions"
    if args.command == "play":
        play(*(getattr(args, k).resolve() for k in ("root","kit","previous","trial","output")), offline=args.offline, study=study)
    else:
        hosted(args.mode, args.root.resolve(), study=study)
