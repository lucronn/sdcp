"""Rebuild both frozen contest drivers and play the registered races in order."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import time


HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
HOSTED = BENCHMARKS / "submission-output/public-roster/hosted-linux"
sys.path.insert(0, str(HOSTED))
from prepare import fetch, stage_kit, verified

SOURCE_SHA = "4d001a9d77f82846725143f9bf8c1b31770c2301844363d2548fc1820d362e3c"
RELEASE = "https://github.com/lucronn/sdcp/releases/download/"
ROADS = (
    ("july-release", "installed", "2026-07-23", None),
    ("july-trial", "candidate", "2026-07-23", None),
    ("september-trial", "candidate", "2026-09-09", "scoring-band-sep09"),
    ("september-release", "installed", "2026-09-09", "scoring-band-sep09"),
)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def compile_helpers(source, book):
    cell, = [c for c in read(book)["cells"] if c["id"] == "native-helpers"]
    subprocess.run([sys.executable, "-c", "".join(cell["source"]) + "\nassert all(results.values())"], cwd=source, check=True)


def stage(root):
    ids = read(HERE / "builds.json")
    pins = read(HOSTED / "inputs.json")
    root.mkdir(parents=True)
    kit = root / "kit"
    stage_kit(kit, pins)
    assert all(digest(kit / file) == value for file, value in pins["files"].items())
    package = verified(fetch(RELEASE + "linux-racing-scoreboard/practice-source.tar.gz"), SOURCE_SHA, "practice source")
    original = verified(fetch(RELEASE + "visible-gate-approach/sdcp-contest.ipynb"), ids["notebook"]["installed"], "released notebook")
    for role in ("installed", "candidate"):
        where = root / role
        with tarfile.open(fileobj=BytesIO(package)) as archive:
            archive.extractall(where, filter="data")
        if role == "candidate":
            subprocess.run(["patch", "-p1", "-i", HERE / "stripe.patch"], cwd=where, check=True)
        book = root / (role + ".ipynb")
        subprocess.run([sys.executable, "build_submission.py", book], cwd=where, check=True)
        assert digest(book) == ids["notebook"][role] and digest(where / "agent.py") == ids["agent.py"][role]
        assert (root / "installed.ipynb").read_bytes() == original
        compile_helpers(where, book)
    env = {**os.environ, "PYTHONPATH": str(kit)}
    subprocess.run(["patch", "-p1", "-i", HERE / "trial-test.patch"], cwd=root / "candidate", check=True)
    for role in ("installed", "candidate"):
        log_path = root / (role + "-tests.log")
        with log_path.open("w") as log:
            subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=root / role,
                           env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        assert "skipped" not in log_path.read_text() and log_path.read_text().rstrip().endswith("OK")
    host = dict(system=platform.system(), arch=platform.machine(), kit_commit=pins["commit"],
                kit_files=len(pins["files"]), official_zip=pins["official_zip_sha256"], practice_source=SOURCE_SHA,
                notebooks=ids["notebook"], github_run=os.environ.get("GITHUB_RUN_ID"))
    (root / "host.json").write_text(json.dumps(host, indent=2) + "\n")


def play(root):
    env = {**os.environ, "PYTHONPATH": str(root / "kit")}
    for name, role, date, salt in ROADS:
        args = [sys.executable, BENCHMARKS / "unfamiliar-paddle/play.py", root / role, root / "kit",
                root / (role + ".ipynb"), root / name, "off_line", "--minutes", "1.5", "--day", date, "--published"]
        if salt:
            args.extend(["--seed-salt", salt])
        with (root / "schedule.jsonl").open("a") as schedule, (root / (name + ".log")).open("x") as log:
            for event in ("start", "finish"):
                if event == "finish":
                    proc = subprocess.run(args, env=env, stdout=log, stderr=subprocess.STDOUT)
                schedule.write(json.dumps(dict(race=name, role=role, event=event, clock_ns=time.monotonic_ns(),
                                               utc=datetime.now(timezone.utc).isoformat())) + "\n")
                schedule.flush()
            proc.check_returncode()
        print("Finished", name, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    root = cli.parse_args().output.resolve()
    stage(root)
    play(root)
