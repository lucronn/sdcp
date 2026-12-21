"""Play the two released notebooks on three fixed shuffles with a native Linux browser."""

from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import runpy
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
STOCK = BENCH / "submission-output/public-roster/hosted-linux"
sys.path.insert(0, str(STOCK))
from prepare import fetch, stage, verified

SHUFFLES = {
    "e": ("2027-01-11", "printed-pairs-jan11-e"),
    "f": ("2027-01-18", "printed-pairs-jan18-f"),
    "g": ("2027-01-26", "moving-prints-jan26-g"),
}
ORDER = ("parent-e", "trial-e", "trial-f", "parent-f", "parent-g", "trial-g")


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def setup(root):
    pins = read(HERE.parent / "frozen.json")
    stage(root / "stock")
    assert (
        sha256((root / "stock/sdcp-contest.ipynb").read_bytes()).hexdigest()
        == pins["trial"]
    )
    previous = "https://github.com/lucronn/sdcp/releases/download/pictured-tetris-input-timing/sdcp-contest.ipynb"
    (root / "parent.ipynb").write_bytes(
        verified(fetch(previous), pins["parent"], "previous notebook")
    )
    kit = root / "kit"
    kit.mkdir()
    for pkg in ("gga", "kaggle_evaluation"):
        shutil.copytree(root / "stock/kit" / pkg, kit / pkg)
    fixture = read(HERE.parents[1] / "deck-choice/fixture.json")["games"]["deck-source"]
    url = (
        "https://codeload.github.com/"
        + fixture["repo"]
        + "/tar.gz/"
        + fixture["revision"]
    )
    with tarfile.open(fileobj=BytesIO(fetch(url))) as tar:
        members = {m.name.partition("/")[2]: m for m in tar if m.isfile()}
        for name, digest in fixture["files"].items():
            dest = kit / "assets/board-1" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(
                verified(tar.extractfile(members[name]).read(), digest, name)
            )
    registry = (HERE / "registry.json").read_bytes()
    (kit / "games.json").write_bytes(
        verified(
            registry,
            "6b716b3f9a2384cce308238437d0af1f3d18fd1ecaab8decaa98e13fbde36c27",
            "small deck registry",
        )
    )
    assert (kit / "games.json").is_file()
    return pins, kit


def play(root):
    root.mkdir(exist_ok=False, parents=True)
    proof = root / "captures"
    proof.mkdir()
    pins, kit = setup(root)
    assert platform.system() == "Linux" and platform.machine() == "x86_64"
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        chrome = browser.version
        browser.close()
    save(
        proof / "machine.json",
        dict(
            os=platform.freedesktop_os_release()["PRETTY_NAME"],
            architecture=platform.machine(),
            python=platform.python_version(),
            chromium=chrome,
            workflow=os.environ.get("GITHUB_RUN_ID"),
            notebooks={k: pins[k] for k in ("parent", "trial")},
            fixture=sha256((kit / "games.json").read_bytes()).hexdigest(),
        ),
    )
    packer = runpy.run_path(str(BENCH / "animated-number-merge/pack_game.py"))
    launches = []
    try:
        for name in ORDER:
            role, board = name.split("-")
            day, salt = SHUFFLES[board]
            book = root / (
                "parent.ipynb" if role == "parent" else "stock/sdcp-contest.ipynb"
            )
            start = datetime.now(timezone.utc).isoformat()
            with (proof / (name + ".log")).open("x") as log:
                args = [
                    sys.executable,
                    BENCH / "unfamiliar-paddle/play.py",
                    root / "stock/source",
                    kit,
                    book,
                    root / name,
                    "board-1",
                    "--minutes",
                    "1",
                    "--day",
                    day,
                    "--seed-salt",
                    salt,
                ]
                result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT)
            launches.append(
                dict(
                    game=name,
                    notebook=pins[role],
                    day=day,
                    salt=salt,
                    started=start,
                    finished=datetime.now(timezone.utc).isoformat(),
                    exit_code=result.returncode,
                )
            )
            save(proof / "launches.json", launches)
            print(name, result.returncode, flush=True)
            result.check_returncode()
    finally:
        for board in SHUFFLES:
            for role in ("parent", "trial"):
                name = role + "-" + board
                if not (root / name / "practice.json").is_file():
                    continue
                folder = proof / name
                folder.mkdir()
                base = proof / ("parent-" + board) / "capture.tar.gz"
                base = base if role == "trial" and base.is_file() else None
                packer["pack"](
                    root / name,
                    folder,
                    folder / "capture.tar.gz",
                    pins[role],
                    base,
                    packer["checksum"](base) if base else None,
                )


if __name__ == "__main__":
    play(Path(sys.argv[1]).resolve())
