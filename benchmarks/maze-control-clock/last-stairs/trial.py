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


BOARDS = {
    "february": ("2026-02-23", ("released", "trial")),
    "march": ("2027-03-09", ("trial", "released")),
    "august": ("2027-08-27", ("released", "trial")),
}


def play_pair(root, board):
    stock, candidate = root / "released", root / "trial"
    build(stock, candidate)
    date, order = (None, ("released", "trial")) if board == "january" else BOARDS[board]
    for role in order:
        stage = root / role
        command = [sys.executable, BENCH / "flight-closing/stock-clock/capture.py", stage,
                   root / (board + "-" + role), "--game", "blarglike", "--minutes", "10" if date is None else "2"]
        if date is not None:
            command.extend(["--practice-date", date])
        subprocess.run(command, check=True)
    sys.path.insert(0, str(BENCH / "flight-closing/stock-clock/steering/held-clearance"))
    from pack import write_archive
    stats = write_archive(root, root / (board + "-cameras.tar.zst"), True,
                          tuple(board + "-" + role for role in order), picture_order="time")
    (root / (board + "-archive.json")).write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--board", choices=(*BOARDS, "january"), default="february")
    args = parser.parse_args()
    play_pair(args.root.resolve(), args.board)
