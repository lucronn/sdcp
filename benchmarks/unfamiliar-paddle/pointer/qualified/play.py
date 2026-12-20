"""Exercise the frozen notebook through the ordinary local gateway, one game at a time."""
import argparse
import os
from pathlib import Path
import subprocess
import sys


def qualify(project, official, parent_kit, pointer_kit, notebook, output, harness):
    output.mkdir(exist_ok=True)
    env = dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1")
    for mode, kit, game in (("mouse", pointer_kit, "court_a"), ("b", parent_kit, "court_b"), ("a", parent_kit, "court_a")):
        run = output / ("trial-" + mode)
        command = [sys.executable, harness / "play.py", project, kit, notebook, run, game]
        with run.with_suffix(".log").open("x") as log:
            subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        subprocess.run([sys.executable, harness / "pack.py", run, run.with_suffix(".tar.xz")], check=True)
        print(mode, "complete", flush=True)
    run = output / "stock"
    with run.with_suffix(".log").open("x") as log:
        subprocess.run([sys.executable, project / "practice_notebook.py", notebook, run,
                        "--official", official, "--games", "all", "--minutes", "0.5",
                        "--practice-date", "2026-07-23", "--hash-frames", "--reuse-tool-catalog"],
                       env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    subprocess.run([sys.executable, harness / "pack.py", run, run.with_suffix(".tar.xz")], check=True)
    print("stock complete", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "official", "parent_kit", "pointer_kit", "notebook", "output", "harness"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    qualify(**vars(parser.parse_args()))
