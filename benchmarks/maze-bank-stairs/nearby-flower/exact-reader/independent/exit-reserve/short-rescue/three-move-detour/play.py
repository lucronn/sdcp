"""Play the registered ten-minute April 17 first attempt and retain both comparisons."""
import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
QUAL = run_path(str(HERE.parent / "qualification/games.py"))["QUALIFICATION"]
SLOT = "three-move-detour-april-17"


def play(project, kit, book, work):
    identity = json.loads((HERE / "identity.json").read_bytes())["candidate"]
    runner = run_path(str(QUAL / "run.py"))["run_job"]
    runner(project, kit, work, "mac", SLOT, "candidate", {"candidate": book}, day="2026-04-17",
           prior="april-17-parent", also_compare="april-17-candidate", expected_notebook=identity)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "kit", "book", "work"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    play(**vars(parser.parse_args()))
