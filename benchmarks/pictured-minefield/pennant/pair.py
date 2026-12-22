"""Run one preregistered pair on an isolated Linux runner and preserve both originals."""

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
HOST = BENCH / "submission-output/public-roster/hosted-linux"
BOARDS = {"f":"2027-02-11", "g":"2027-02-13", "h":"2027-02-15", "i":"2027-02-17"}


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def run(board, root, *, study=HERE, schedule=BOARDS, order=None, trial_book=None):
    assert platform.system() == "Linux" and platform.machine() == "x86_64"
    captures = root / "captures"
    captures.mkdir(parents=True, exist_ok=False)
    pins = read(study / "frozen.json")
    subprocess.run([sys.executable, HOST / "prepare.py", root / "organizer"], check=True)
    subprocess.run([sys.executable, HERE.parent / "prepare.py", root / "organizer/kit", root / "kit"], check=True)
    package = HERE.parent / "visible-help/practice-source.tar.gz"
    assert sha256(package.read_bytes()).hexdigest() == pins["parent_source"]
    with tarfile.open(package) as archive:
        archive.extractall(root / "practice", filter="data")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        chromium = browser.version
        browser.close()
    save(captures / "host.json", dict(board=board, system=platform.freedesktop_os_release()["PRETTY_NAME"],
        arch=platform.machine(), python=platform.python_version(), chromium=chromium,
        cores=len(os.sched_getaffinity(0)), workflow=os.environ.get("GITHUB_RUN_ID"),
        attempt=os.environ.get("GITHUB_RUN_ATTEMPT"), commit=os.environ.get("GITHUB_SHA")))
    books = {"release": HERE.parent / "visible-help/trial.ipynb", "trial": trial_book or study / "trial.ipynb"}
    if order is None:
        order = ("release","trial") if board in ("f","h") else ("trial","release")
    failures = []
    for role in order:
        book = books[role]
        assert sha256(book.read_bytes()).hexdigest() == pins[role]
        output = captures / role
        output.mkdir()
        raw = root / role
        started = datetime.now(UTC).isoformat()
        with (output / "play.log").open("w") as log:
            game = subprocess.run([sys.executable, BENCH / "unfamiliar-paddle/play.py",
                root / "practice", root / "kit", book, raw, "board-1", "--minutes", "1",
                "--day", schedule[board], "--seed-salt", "pennant-" + board], stdout=log, stderr=subprocess.STDOUT)
        save(output / "launch.json", dict(role=role, started=started, finished=datetime.now(UTC).isoformat(),
            returncode=game.returncode, board=board, notebook=pins[role]))
        if game.returncode:
            failures.append(role)
            continue
        subprocess.run([sys.executable, BENCH / "animated-number-merge/pack_game.py",
            raw, output, output / "game.tar.gz", pins[role]], check=True)
        print(board, role, read(output / "gateway.json")["steps"], flush=True)
    if failures:
        raise RuntimeError(f"Organizer process failed for {failures}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=BOARDS)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    run(args.board, args.root.resolve())
