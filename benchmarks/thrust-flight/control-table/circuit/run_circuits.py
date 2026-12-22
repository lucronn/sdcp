"""Download and rebuild both public notebooks, then run the four registered circuits serially."""

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import file_digest
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from time import monotonic_ns
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE.parent / "protocol.json").read_bytes())
SLOTS = (
    ("clocked-release", "released", True),
    ("clocked-trial", "trial", True),
    ("ordinary-trial", "trial", False),
    ("ordinary-release", "released", False),
)
ASSETS = {
    "released": (
        "visible-gate-approach",
        "sdcp-contest.ipynb",
        "practice-source.tar.gz",
        PINS["source"],
    ),
    "trial": (
        "flight-control-tables",
        "flight-table-trial.ipynb",
        "flight-table-source.tar.gz",
        PINS["trial_source"],
    ),
}


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def download(folder, tag, name, sha):
    path = folder / name
    url = "https://github.com/lucronn/sdcp/releases/download/" + tag + "/" + name
    with urlopen(
        Request(url, headers={"User-Agent": "sdcp-contest-qualification"}), timeout=90
    ) as response:
        value = response.read()
    path.write_bytes(value)
    if digest(path) != sha:
        raise ValueError("Unexpected public asset " + name)
    return path


def stage(root, organizer):
    assert digest(organizer) == PINS["organizer"]
    stage_notebooks(root)


def stage_notebooks(root):
    root.mkdir()
    for role, (tag, book, archive, src_sha) in ASSETS.items():
        where = root / role
        where.mkdir()
        published = download(where, tag, book, PINS[role])
        package = download(where, tag, archive, src_sha)
        src = where / "source"
        src.mkdir()
        with tarfile.open(package) as t:
            t.extractall(src, filter="data")
        rebuilt = where / "rebuilt.ipynb"
        subprocess.run(
            [sys.executable, "build_submission.py", rebuilt], cwd=src, check=True
        )
        assert published.read_bytes() == rebuilt.read_bytes()
        cell = next(
            c
            for c in json.loads(published.read_bytes())["cells"]
            if c["id"] == "native-helpers"
        )
        subprocess.run(
            [
                sys.executable,
                "-c",
                "".join(cell["source"]) + "\nassert all(results.values())",
            ],
            cwd=src,
            check=True,
        )
    with (root / "packaged-tests.txt").open("x") as out:
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=root / "trial/source",
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
    text = (root / "packaged-tests.txt").read_text()
    assert (
        "Ran 549 tests" in text
        and text.rstrip().endswith("OK")
        and "skipped" not in text
    )
    print("Rebuilt both published notebooks and passed 549 package tests", flush=True)


def play(root, organizer, slots=SLOTS):
    dest = root / "runs"
    dest.mkdir()
    log = root / "schedule.jsonl"

    def stamp(slot, evt, **info):
        with log.open("a") as f:
            f.write(
                json.dumps(
                    dict(
                        slot=slot,
                        event=evt,
                        utc=datetime.now(timezone.utc).isoformat(),
                        monotonic_ns=monotonic_ns(),
                        load_average=os.getloadavg(),
                        **info,
                    )
                )
                + "\n"
            )

    (root / "host.json").write_text(
        json.dumps(
            dict(
                cpus=os.cpu_count(),
                system=platform.system(),
                release=platform.release(),
                arch=platform.machine(),
                python=platform.python_version(),
            ),
            indent=2,
        )
        + "\n"
    )
    for slot, role, clocks in slots:
        where = root / role
        book = where / ASSETS[role][1]
        assert digest(book) == PINS[role]
        args = [
            sys.executable,
            "practice_notebook.py",
            book,
            dest / slot,
            "--official",
            organizer,
            "--games",
            "all",
            "--minutes",
            ".5",
            "--practice-date",
            "2026-07-23",
            "--reuse-tool-catalog",
            "--hash-frames",
        ]
        if clocks:
            args.append("--profile-decisions-mapped")
        stamp(slot, "start", role=role, clocks=clocks, notebook=PINS[role])
        with (dest / (slot + ".log")).open("x") as out:
            proc = subprocess.run(
                args, cwd=where / "source", stdout=out, stderr=subprocess.STDOUT
            )
        stamp(slot, "finish", status=proc.returncode)
        proc.check_returncode()
        print("Finished", slot, flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("stage", "play"))
    parser.add_argument("root", type=lambda p: Path(p).resolve())
    parser.add_argument("organizer", type=lambda p: Path(p).resolve())
    cli = parser.parse_args()
    (stage if cli.operation == "stage" else play)(cli.root, cli.organizer)
