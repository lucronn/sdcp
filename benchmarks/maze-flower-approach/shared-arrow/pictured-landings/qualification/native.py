"""Run the registered first Ubuntu games and retain their receipts even if the clock stops."""

import argparse
from datetime import date
import json
import os
from pathlib import Path
import platform
import re
from runpy import run_path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
TEN_MINUTES = HERE.parents[1] / "ten-minutes"
PINS = {
    "parent": BENCH / "numbered-tiles/line-clicks/qualification/release.json",
    "trial": HERE / "release.json",
}
TRIAL_PACKAGE = HERE.parent / "package.json"
DAYS = {"oct18": ("2033-10-18", ("parent", "trial")), "oct19": ("2033-10-19", ("trial", "parent"))}


SECONDS = 120


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def stage(root, role):
    package = root / "packages" / role
    pin = read(PINS[role])
    prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
    prepare["stage"](package, notebook_release=pin, keep_source_archive=True)
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](package)
    (package / "installed").symlink_to("source", target_is_directory=True)
    shutil.copyfile(package / "stage.json", root / "evidence" / (role + "-stage.json"))
    if role == "trial":
        shutil.copyfile(TRIAL_PACKAGE, package / "package.json")
        expected = read(package / "package.json")
        assert sorted(p.name for p in (package / "source").glob("*.so")) == expected["native_helpers"]
        assert read(package / "stage.json")["agent"] == expected["agent"]
    return package


def check_suite(root, package):
    log = root / "evidence/installed-tests.txt"
    with log.open("wb") as out:
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                       cwd=package / "source", env={**os.environ, "PYTHONPATH": str(package / "kit")},
                       stdout=out, stderr=subprocess.STDOUT, check=True)
    result = log.read_text()
    count = read(package / "package.json")["installed_tests"]
    assert re.search(rf"^Ran {count} tests in ", result, re.M) and result.rstrip().endswith("OK")
    assert "skipped" not in result


def stock(root, package):
    check_suite(root, package)
    subprocess.run([sys.executable, BENCH / "unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py",
                    root / "stock", "--candidate", package, "--kit", package / "kit", "--saves",
                    "--expected-notebook", read(PINS["trial"])["notebook"]], check=True)
    run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"](
        root / "stock/records", root / "evidence/ubuntu-stock.tar.gz")


def one(operation, root, day, role):
    sys.path.insert(0, str(TEN_MINUTES))
    package = root / "packages" / role
    folder = root / "games" / role
    board_date = DAYS[day][0]
    if operation == "play":
        from play import play
        play(role, package, package / "kit", folder, pins=read(PINS[role]),
             board_date=date.fromisoformat(board_date), seconds=SECONDS)
    else:
        from audit import audit
        from camera_stream import verify
        from opening_evidence import opening_after_first_arrow
        part = folder.with_name(role + "-camera.zst.part")
        if part.exists():
            receipt = verify(part, folder / "turns.jsonl")
            part.rename(folder / "decisions.zst")
            save(folder / "camera.json", receipt)
        audit(role, package / "installed", package / "kit", folder, root / "records" / role,
              expected_seconds=SECONDS, day=board_date, pins=read(PINS[role]), opening_reader=opening_after_first_arrow)


def pair(root, day, study=None):
    evidence = root / "evidence"
    _, order = DAYS[day]
    for role in order:
        stage(root, role)
    (root / "games").mkdir()
    codes = {}
    for role in order:
        codes[role] = {}
        for operation in ("play", "audit"):
            with (evidence / f"{role}-{operation}.log").open("wb") as log:
                study_args = ["--study", str(study)] if study else []
                run = subprocess.run([sys.executable, __file__, operation, root, day, role, *study_args],
                                     stdout=log, stderr=subprocess.STDOUT)
            codes[role][operation] = run.returncode
            save(evidence / "operations.json", codes)
    if all(codes[role]["audit"] == 0 for role in order):
        sys.path.insert(0, str(TEN_MINUTES))
        from pack import pack
        pack(root / "games", root / "records", evidence / "pair")
    else:
        # Keep the first actual camera, clock and ledger for a separate audit.
        for folder in ("games", "records"):
            if (root / folder).exists():
                (root / folder).rename(evidence / folder)
    if any(code for results in codes.values() for code in results.values()):
        raise SystemExit("One or more native operations failed; first receipts retained.")


def main():
    global DAYS, PINS, TRIAL_PACKAGE, SECONDS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("run", "play", "audit", "stage"))
    parser.add_argument("root", type=Path)
    parser.add_argument("case")
    parser.add_argument("role", nargs="?", choices=PINS)
    parser.add_argument("--study", type=Path, help="Registered board dates, play order and package pins")
    args = parser.parse_args()
    if args.study:
        args.study = args.study.resolve()
        study = read(args.study)
        DAYS = study["days"]
        SECONDS = study.get("seconds", 120)
        if type(SECONDS) is not int or SECONDS <= 0:
            parser.error("Study seconds must be a positive integer")
        PINS = {role: args.study.parent / study["pins"][role] for role in ("parent", "trial")}
        TRIAL_PACKAGE = args.study.parent / study["trial_package"]
    if args.case not in (*DAYS, "stock"):
        parser.error(f"Unknown study case: {args.case}")
    root = args.root.resolve()
    if args.operation != "run" and args.role is None:
        parser.error(f"{args.operation} requires a role")
    if args.operation == "stage":
        (root / "evidence").mkdir(parents=True, exist_ok=True)
        stage(root, args.role)
        return
    if args.operation != "run":
        one(args.operation, root, args.case, args.role)
        return
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    save(evidence / "environment.json", {"system": platform.platform(), "machine": platform.machine(),
         "python": platform.python_version(), "os_release": platform.freedesktop_os_release()["PRETTY_NAME"],
         "run_id": os.environ.get("GITHUB_RUN_ID"), "commit": os.environ.get("GITHUB_SHA"), "case": args.case})
    if args.case == "stock":
        stock(root, stage(root, "trial"))
    else:
        pair(root, args.case, args.study)


if __name__ == "__main__":
    main()
