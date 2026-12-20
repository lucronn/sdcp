"""Play the registered first attempts with the ordinary Mac practice organizer."""
import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
QUALIFICATION = HERE.parents[5] / "qualification"
BOARDS = {
    "april-regression": ("2026-04-24", 352),
    "september-regression": ("2026-09-16", 1504),
    "april-17": ("2026-04-17", 352),
    "april-11": ("2026-04-11", None),
    "june-08": ("2026-06-08", None),
    "december-holdout": ("2026-12-21", None),
}


def roles(board):
    return ("candidate", "parent") if board == "june-08" else ("parent", "candidate")


def identities():
    installed = json.loads((QUALIFICATION / "identity.json").read_bytes())
    candidate = json.loads((HERE.parent / "identity.json").read_bytes())
    return dict(parent=installed["parent"], parent_agent=installed["parent_agent"],
                candidate=candidate["candidate"], candidate_agent=candidate["agent_sha256"])


def play(board, project, kit, installed, candidate, work, *, ids=None, day=None, order=None):
    if day is None:
        day, _ = BOARDS[board]
    work.mkdir(parents=True, exist_ok=True)
    slots = []
    books = dict(parent=installed, candidate=candidate)
    if ids is None:
        ids = identities()
    run_job = run_path(str(QUALIFICATION / "run.py"))["run_job"]
    for role in order or roles(board):
        slot = f"{board}-{role}"
        run_job(project, kit, work, "mac", slot, role, books, day=day,
                prior=slots[-1] if slots else None, expected_notebook=ids[role])
        slots.append(slot)
    collect = run_path(str(QUALIFICATION / "collect.py"))["collect"]
    packer = HERE.parents[6] / "unfamiliar-paddle" / "pack.py"
    collect(work, work / "archives", packer, slots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=BOARDS)
    for name in ("project", "kit", "installed", "candidate", "work"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    play(**vars(parser.parse_args()))
