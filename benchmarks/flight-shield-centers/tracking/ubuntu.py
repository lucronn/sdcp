"""Run the two registered courses with opposite starting orders."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
import sys

from build import build
from tracking import BENCH, EARLIER, HERE, SELECTED, read, verify_kit

sys.path.insert(0, str(EARLIER))
from camera import archive
from flight_pair import play_registered

ORDER = {"i": ("trial", "selected"), "j": ("selected", "trial")}


def check_recordings():
    for case in ("g", "h"):
        report = read(HERE / f"{case}.json")
        samples = (HERE / f"{case}-tracks.jsonl").read_bytes()
        if (report["course"] != case or not report["passed"] or not all(report["checks"].values())
                or sha256(samples).hexdigest() != report["samples_sha256"]):
            raise ValueError(f"Recording {case} did not pass the registered checks")


def run(root, case):
    check_recordings()
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    selected = root / "selected"
    trial = root / "trial"
    kit = selected / "kit"
    release = read(SELECTED / "selection.json")
    stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(selected, notebook_release=release, keep_source_archive=True)
    verify_kit(kit)
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](selected)
    (selected / "installed").symlink_to(selected / "source", target_is_directory=True)
    record = build(selected / "practice-source.tar.gz", kit, trial)
    if record != read(HERE / "package.json"):
        raise ValueError("The trial build differs from the registered package")
    for path in (selected / "stage.json", trial / "package.json", trial / "installed-tests.txt"):
        shutil.copyfile(path, evidence / f"{case}-{path.name}")
    pins = {"selected": release["notebook"], "trial": record["notebook"]}
    live = root / "live"
    for role in ORDER[case]:
        play_registered(live, case, role, root / role, kit, pins[role], f"cockpit-motion-{case}")
    print(archive(live, case, evidence / f"ubuntu-{case}.tar.gz"), flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda path: Path(path).resolve())
    cli.add_argument("case", choices=ORDER)
    args = cli.parse_args()
    run(args.root, args.case)
