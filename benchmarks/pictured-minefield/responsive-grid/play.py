"""Play one registered layout with the public notebook or its frozen variant."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
HOST = BENCH / "submission-output/public-roster/hosted-linux"
PINS = {
    "release": "pictured-second-player",
    "notebook": "66749a054430baf595405886e75a73b3beb62912e0ae5f79ec46ce7bc60d7b19",
    "source": "c53ae728ffb00bea65a210257fb9d50be99480ea215854c21a9eb0c6dd3150d8",
}
CASES = {
    "a": ([375, 740], "2027-02-11", "pennant-f"),
    "b": ([413, 735], "2027-03-03", "responsive-march-three"),
    "c": ([900, 760], "2027-02-11", "pennant-f"),
}
SCHEDULE = {
    "calibration": ("a", ("release",)),
    "candidate": ("a", ("trial",)),
    "heldout": ("b", ("trial", "release")),
    "control": ("c", ("release", "trial")),
}


def settings(study):
    if study == HERE:
        return PINS, CASES, SCHEDULE, "test_responsive_minefield.py", (600, 605)
    config = json.loads((study / "practice.json").read_bytes())
    pins = dict(release=config["parent"], source=config["source"], notebook=config["notebook"])
    return pins, config["cases"], config["schedule"], config["test_file"], tuple(config["test_counts"])


def baseline_patches(study, config):
    patches = config.get("baseline_patch", [])
    if isinstance(patches, str):
        patches = [patches]
    return [(study / patch).resolve() for patch in patches]


def patched_book(root, role, parent_source, patches, expected):
    source = root / (role + "-source")
    book = root / (role + ".ipynb")
    shutil.copytree(parent_source, source)
    for patch in patches:
        subprocess.run(["patch", "-p1", "-i", str(patch.resolve())], cwd=source, check=True)
    subprocess.run([sys.executable, "build_submission.py", book], cwd=source, check=True)
    assert sha256(book.read_bytes()).hexdigest() == expected
    return source, book


def run(mode, root, study=HERE):
    pins, cases, schedule, _, _ = settings(study)
    case, order = schedule[mode]
    viewport, date, salt = cases[case]
    stage = root / "staged"
    kit = root / "fixture"
    root.mkdir(parents=True, exist_ok=False)
    runpy.run_path(str(HOST / "prepare.py"))["stage"](stage, notebook_release=pins)
    runpy.run_path(str(HERE.parent / "prepare.py"))["prepare"](stage / "kit", kit)
    registry = json.loads((kit / "games.json").read_bytes())
    registry["default_viewport"] = viewport
    (kit / "games.json").write_text(json.dumps(registry, indent=2) + "\n")
    books = {"release": stage / "sdcp-contest.ipynb"}
    parent_source = stage / "source"
    config = {} if study == HERE else json.loads((study / "practice.json").read_bytes())
    patches = baseline_patches(study, config)
    if patches or "trial" in order:
        builds = json.loads((study / "builds.json").read_bytes())
    if patches:
        parent_source, books["release"] = patched_book(
            root, "release", parent_source, patches, builds["release"]["notebook"]
        )
    if "trial" in order:
        _, books["trial"] = patched_book(
            root, "trial", parent_source, [study / "reader.patch"], builds["trial"]["notebook"]
        )
    pack = runpy.run_path(str(BENCH / "animated-number-merge/pack_game.py"))["pack"]
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        version = browser.version
        browser.close()
    for role in order:
        out = root / (role + "-raw")
        receipt = root / "captures" / case / role
        receipt.mkdir(parents=True)
        book = books[role]
        host = dict(
            case=case,
            role=role,
            date=date,
            salt=salt,
            viewport=viewport,
            system=platform.system(),
            arch=platform.machine(),
            browser=version,
            notebook=sha256(book.read_bytes()).hexdigest(),
        )
        (receipt / "host.json").write_text(json.dumps(host, indent=2) + "\n")
        with (receipt / "play.log").open("w") as log:
            subprocess.run(
                [
                    sys.executable,
                    BENCH / "unfamiliar-paddle/play.py",
                    stage / "source",
                    kit,
                    book,
                    out,
                    "board-1",
                    "--minutes",
                    "1",
                    "--day",
                    date,
                    "--seed-salt",
                    salt,
                ],
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        pack(out, receipt, receipt / "game.tar.gz", host["notebook"])
        print(case, role, host["notebook"], flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode")
    parser.add_argument("--study", type=Path, default=HERE)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    run(args.mode, args.root.resolve(), args.study.resolve())
