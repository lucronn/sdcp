"""Rebuild the registered contestant from the released source and play the held-out pair."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def build(stock, candidate):
    pins = json.loads((HERE / "identity.json").read_bytes())
    def check(folder, expected):
        if (digest(folder / "sdcp-contest.ipynb") != expected["notebook"] or
                digest(folder / "source/agent.py") != expected["agent"]):
            raise ValueError("Notebook or player source differs from registration")
    check(stock, pins["release"])
    candidate.mkdir()
    (candidate / "kit").symlink_to((stock / "kit").resolve(), target_is_directory=True)
    source = candidate / "source"
    shutil.copytree(stock / "source", source, ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run(["git", "apply", "--no-index", str(HERE / "agent.py.patch")], cwd=source, check=True)
    subprocess.run([sys.executable, source / "build_submission.py", candidate / "sdcp-contest.ipynb"],
                   cwd=source, check=True)
    check(candidate, pins["trial"])
    subprocess.run([sys.executable, HERE / "test_deadline.py", source], check=True)


def play_pair(root):
    stock, candidate = root / "released", root / "trial"
    build(stock, candidate)
    for stage in (stock, candidate):
        subprocess.run([sys.executable, BENCH / "flight-closing/stock-clock/capture.py", stage,
                        root / ("february-" + stage.name), "--game", "blarglike", "--minutes", "2",
                        "--practice-date", "2026-02-23"], check=True)
    sys.path.insert(0, str(BENCH / "flight-closing/stock-clock/steering/held-clearance"))
    from pack import write_archive
    stats = write_archive(root, root / "february-cameras.tar.zst", True,
                          ("february-released", "february-trial"), picture_order="time")
    (root / "february-archive.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    play_pair(parser.parse_args().root.resolve())
