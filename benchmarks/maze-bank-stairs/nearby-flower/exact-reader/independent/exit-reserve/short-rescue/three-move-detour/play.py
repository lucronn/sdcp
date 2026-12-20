"""Play one registered ten-minute first attempt and retain both comparisons."""
import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
QUAL = run_path(str(HERE.parent / "qualification/games.py"))["QUALIFICATION"]
BOARDS = {
    "april-17": ("2026-04-17", "april-17", 352),
    "april-24": ("2026-04-24", "april-regression", 10320),
    "september-16": ("2026-09-16", "september-regression", 1632),
}


def play(project, kit, book, work, board="april-17"):
    identity = json.loads((HERE / "identity.json").read_bytes())["candidate"]
    runner = run_path(str(QUAL / "run.py"))["run_job"]
    date, reference, _ = BOARDS[board]
    if board != "april-17":
        first = json.loads((HERE / "april-17.json").read_bytes())
        if not first["passed"] or first["notebook"] != identity:
            raise ValueError("The registered April 17 game must qualify before these two comparisons")
    runner(project, kit, work, "mac", "three-move-detour-" + board, "candidate", {"candidate": book},
           day=date, prior=reference + "-parent", also_compare=reference + "-candidate", expected_notebook=identity)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "kit", "book", "work"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    parser.add_argument("--board", choices=BOARDS, default="april-17")
    play(**vars(parser.parse_args()))
