"""Prepare a one-line ship movement trial and play the four registered episodes."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RELEASED = "2389ee08f07f9d84549137f51f73330a9da6f8f1ed0c0dbb3dcee163dd6f8d90"
RELEASED_AGENT = "7cd75b6a569cc86c5e441d01e52479ca3be5d77b75cce86def420634af1549b6"
CASES = (("stock", "released"), ("stock", "trial"), ("fresh", "trial"), ("fresh", "released"))
SALT = "current-hull-steering-a"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(root, source, kit):
    assert digest(source / "agent.py") == RELEASED_AGENT
    identity = {}
    for name in ("released", "trial"):
        stage = root / name
        stage.mkdir()
        (stage / "kit").symlink_to(kit, target_is_directory=True)
        code = stage / "source"
        if name == "released":
            code.symlink_to(source, target_is_directory=True)
        else:
            shutil.copytree(source, code, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
            file = code / "agent.py"
            original = file.read_text()
            prior = "            if self.last_ship:\n                sx, sy = self.last_ship"
            revised = "            if ship is not None:\n                sx, sy = self.last_ship"
            assert original.count(prior) == 1
            file.write_text(original.replace(prior, revised))
        book = stage / "sdcp-contest.ipynb"
        subprocess.run([sys.executable, code / "build_submission.py", book], check=True)
        identity[name] = {"notebook": digest(book), "agent": digest(code / "agent.py")}
    assert identity["released"]["notebook"] == RELEASED
    assert identity["trial"]["notebook"] != RELEASED
    (root / "identity.json").write_text(json.dumps(identity, indent=2) + "\n")


def play(root):
    identity = json.loads((root / "identity.json").read_text())
    for course, name in CASES:
        stage = root / name
        assert digest(stage / "sdcp-contest.ipynb") == identity[name]["notebook"]
        assert digest(stage / "source/agent.py") == identity[name]["agent"]
        out = root / (course + "-" + name)
        if (out / "practice.json").is_file():
            assert json.loads((out / "practice.json").read_bytes())["notebook_sha256"] == identity[name]["notebook"]
            continue
        cmd = [sys.executable, HERE.parent / "capture.py", stage, out, "--minutes", "2"]
        if course == "fresh":
            cmd.extend(["--seed-salt", SALT])
        with (root / (out.name + ".log")).open("x") as log:
            print("Playing", out.name, flush=True)
            subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--prepare", nargs=2, type=Path, metavar=("PRACTICE_SOURCE", "ORGANIZER_KIT"))
    args = cli.parse_args()
    if args.prepare:
        prepare(args.root.resolve(), *(path.resolve() for path in args.prepare))
    else:
        play(args.root.resolve())
