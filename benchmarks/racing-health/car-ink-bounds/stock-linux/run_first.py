"""Check a fresh Linux guest and retain the first attempt at the full stock schedule."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parent
BROWSER_DIGEST = "5e54e885a49c64cb089ff00b3c8849055092c2c7f18295452d1fbbf93ebb3477"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def record(name, data):
    temp = ROOT / (name + ".tmp")
    temp.write_text(json.dumps(data, indent=2) + "\n")
    temp.replace(ROOT / name)


def preflight():
    expected = json.loads((ROOT / "inputs.json").read_bytes())
    inputs = {name: sha(ROOT / name) for name in expected}
    if inputs != expected or not (ROOT / "official/games.json").is_file():
        raise ValueError("The staged notebook, kit or launcher does not match the registered run")
    cache = Path.home() / ".cache/ms-playwright"
    shells = [path for path in cache.rglob("*") if path.name in {"headless_shell", "chrome-headless-shell"}
              and path.is_file() and os.access(path, os.X_OK)]
    shell, = shells
    browser = sha(shell)
    cpus = len(os.sched_getaffinity(0))
    if browser != BROWSER_DIGEST or cpus != 6 or platform.machine() != "aarch64":
        raise ValueError("This study uses the registered six-vCPU ARM64 guest and Chromium build")
    return dict(inputs=inputs, observer=sha(ROOT / "observe.py"), browser=browser,
                architecture=platform.machine(), kernel=platform.release(), python=platform.python_version(),
                cpus=cpus)


def run(stage):
    with (ROOT / "first-start.json").open("x") as marker:
        json.dump({"utc": datetime.now(timezone.utc).isoformat()}, marker)
    record("stage.json", stage)
    status = subprocess.run([sys.executable, ROOT / "observe.py", ROOT], cwd=ROOT).returncode
    record("exit.json", {"exit_code": status})
    files = ["stage.json", "first-start.json", "exit.json", "schedule.log", "cpu-samples.jsonl",
             "launch-full.json", "proof-full"]
    if status:
        for folder in ("save-competition", "save-dataset", "participant", "gateway"):
            for name in ("process.log", "entry.json", "submission.parquet", "result.json", "gga_run_details.json"):
                files.append(f"raw-full/{folder}/{name}")
    archive = ROOT / "linux-originals.tar.gz"
    with tarfile.open(archive, "x:gz") as tar:
        for name in files:
            if (ROOT / name).exists():
                tar.add(ROOT / name, arcname=name)
    record("finished.json", {"archive": sha(archive), "exit_code": status})
    return status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("stage", "run"))
    args = parser.parse_args()
    stage = preflight()
    if args.command == "stage":
        print(json.dumps(stage, indent=2))
    else:
        raise SystemExit(run(stage))
