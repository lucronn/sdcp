"""Build a host-local project for practice and tests with the frozen participant and observer."""

import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path


def stage(root, project):
    ids = json.loads((root / "identity.json").read_bytes())
    target = root / "candidate-project"
    target.mkdir()
    assert (
        sha256((root / "candidate.ipynb").read_bytes()).hexdigest() == ids["candidate"]
    )
    for file in project.iterdir():
        if file.is_file() and file.suffix in (
            ".py",
            ".c",
            ".so",
            ".html",
            ".json",
            ".png",
        ):
            shutil.copy2(file, target / file.name)
    for name in ("tests", "practice_assets"):
        shutil.copytree(
            project / name, target / name, ignore=shutil.ignore_patterns("__pycache__")
        )
    for file in (root / "trial-runtime").iterdir():
        if file.is_file() and file.suffix in (".py", ".so"):
            shutil.copy2(file, target / file.name)
    shutil.copy2(root / "cave_practice_digits.py", target / "cave_practice_digits.py")
    for name, key in (
        ("agent.py", "candidate_agent"),
        ("cave_practice_digits.py", "candidate_observer"),
    ):
        assert sha256((target / name).read_bytes()).hexdigest() == ids[key]
    return target


if __name__ == "__main__":
    print(stage(*map(Path, sys.argv[1:])))
