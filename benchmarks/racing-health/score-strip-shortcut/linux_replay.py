"""Build both frozen notebook sources on Ubuntu and time their original eight native races."""

from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys

from driver_profile import HERE, benchmark, read

sys.path.insert(
    0, str(HERE.parents[1] / "submission-output/public-roster/hosted-linux")
)
from prepare import stage, fetch


def execute(root):
    base = root / "base"
    stage(base, notebook_release=read(HERE / "release.json"))
    pins = read(HERE / "builds.json")
    selected = base / "source"
    trial = root / "trial"
    shutil.copytree(
        selected, trial, ignore=shutil.ignore_patterns("__pycache__", "*.so")
    )
    subprocess.run(
        ["patch", "-p1", "-i", HERE / "planner.patch"], cwd=trial, check=True
    )
    for role, source, book in (
        ("release", selected, base / "sdcp-contest.ipynb"),
        ("trial", trial, root / "trial.ipynb"),
    ):
        subprocess.run(
            [sys.executable, "build_submission.py", book], cwd=source, check=True
        )
        assert sha256(book.read_bytes()).hexdigest() == pins[role]["notebook"]
        assert (
            sha256((source / "agent.py").read_bytes()).hexdigest()
            == pins[role]["agent"]
        )
        [cell] = [c for c in read(book)["cells"] if c["id"] == "native-helpers"]
        expected = read(HERE / "package.json")["native_helpers"]
        subprocess.run(
            [
                sys.executable,
                "-c",
                "".join(cell["source"])
                + f"\nassert set(results)=={set(expected)!r} and all(results.values())",
            ],
            cwd=source,
            check=True,
        )
    history = HERE.parent / "shorter-sideways-driver"
    manifest = read(history / "archives.json")
    previous = read(history / "results.json")["roads"]
    assets = root / "captures"
    assets.mkdir()
    for name, row in previous.items():
        item = manifest["groups"][row["selected"]][name]
        f = assets / item["asset"]
        f.write_bytes(
            fetch(
                "https://github.com/lucronn/sdcp/releases/download/"
                + manifest["release"]
                + "/"
                + item["asset"]
            )
        )
    out = root / "evidence"
    out.mkdir()
    result = benchmark(assets, selected, trial, base / "kit", out)
    (out / "samples.json").write_bytes(
        gzip.decompress((out / "driver-timing.json.gz").read_bytes())
    )
    (out / "driver-timing.json.gz").unlink()
    assert platform.system() == "Linux" and platform.machine() == "x86_64"
    stamp = {
        "run": os.environ.get("GITHUB_RUN_ID"),
        "os": platform.system(),
        "arch": platform.machine(),
        "builds": pins,
        "stage": read(base / "stage.json"),
    }
    (out / "host.json").write_text(json.dumps(stamp, indent=2) + "\n")
    print(result["timing"], flush=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    execute(p.parse_args().root.resolve())
