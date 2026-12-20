"""Run the host project suite against the sources used to build the trial."""

import os
import shutil
import subprocess
import sys
from pathlib import Path


def suite(project, stage, official):
    for pattern in ("*.so", "*.html", "*.png", "*-results.json"):
        for path in project.glob(pattern):
            shutil.copy2(path, stage / path.name)
    for name in ("tests", "practice_assets"):
        shutil.copytree(project / name, stage / name, dirs_exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(official), PYTHONDONTWRITEBYTECODE="1")
    subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=stage,
        env=env,
        check=True,
    )


if __name__ == "__main__":
    suite(*(Path(arg).resolve() for arg in sys.argv[1:]))
