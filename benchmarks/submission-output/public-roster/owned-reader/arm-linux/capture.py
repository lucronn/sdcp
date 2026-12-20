"""Run the installed stock Linux launcher and retain the organizer's original files."""

import argparse
from datetime import UTC, datetime
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

from retain import retain


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def capture(root, name):
    schedules = {
        "short": ["--roster-minutes", "0.5"],
        "full": ["--public-roster"],
        "cave-120": ["--game", "cavebots", "--minutes", "2"],
    }
    options = schedules[name]
    notebook = root / "current.ipynb"
    launcher = root / "rehearse.py"
    kit = root / "official"
    venv = root / ".venv"
    browsers = Path.home() / ".cache/ms-playwright"
    raw, retained = root / ("raw-" + name), root / ("proof-" + name)
    if raw.exists() or retained.exists():
        raise FileExistsError("Use a new output directory for each first attempt")
    archives = [p for p in browsers.iterdir() if p.name.startswith("chromium_headless_shell-")]
    shell_names = {"headless_shell", "chrome-headless-shell"}
    (shell,) = [
        p for archive in archives for p in archive.rglob("*")
        if p.name in shell_names and p.is_file() and os.access(p, os.X_OK)
    ]
    packages = {}
    for requirement in (root / "requirements.txt").read_text().splitlines():
        package, requested = requirement.split("==")
        version = metadata.version(package)
        if version != requested:
            raise ValueError(f"{package}: expected {requested}, found {version}")
        packages[package] = version
    system = {
        "os": platform.freedesktop_os_release()["PRETTY_NAME"],
        "architecture": platform.machine(),
        "kernel": platform.release(),
        "cpus_available": len(os.sched_getaffinity(0)),
        "memory_kib": int(Path("/proc/meminfo").read_text().splitlines()[0].split()[1]),
        "python": platform.python_version(),
        "packages": packages,
        "browser": subprocess.check_output([shell, "--version"], text=True).strip(),
        "browser_sha256": digest(shell),
        "organizer_zip_sha256": digest(root / "generalist-gaming-agent.zip"),
    }
    started = datetime.now(UTC).isoformat()
    clock = time.monotonic()
    proc = subprocess.run([sys.executable, launcher, *options, notebook, kit, venv, browsers, raw])
    receipt = {
        "options": options,
        "started_utc": started,
        "wall_s": round(time.monotonic() - clock, 3),
        "exit_code": proc.returncode,
    }
    (root / ("launch-" + name + ".json")).write_text(json.dumps(receipt, indent=2) + "\n")
    proc.check_returncode()
    retain(raw, notebook, kit, launcher, retained)
    (retained / "launch.json").write_text(json.dumps(receipt, indent=2) + "\n")
    (retained / "machine.json").write_text(json.dumps(system, indent=2) + "\n")
    for save in ("save-competition", "save-dataset"):
        (retained / save / "process.log").write_bytes((raw / save / "process.log").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("name", choices=("short", "full", "cave-120"))
    args = parser.parse_args()
    capture(args.root.resolve(), args.name)
