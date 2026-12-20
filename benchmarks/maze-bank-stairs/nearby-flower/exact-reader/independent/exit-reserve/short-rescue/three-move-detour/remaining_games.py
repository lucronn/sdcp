"""Play and package one registered full-length game on a remaining known board."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
QUAL = run_path(str(HERE.parent / "qualification/games.py"))["QUALIFICATION"]
PACKER = QUAL.parents[1] / "unfamiliar-paddle/pack.py"
BOARDS = {"july": ("2026-07-23", 4266), "november": ("2026-11-11", 3692), "june": ("2026-06-15", 9828)}


def play(board, project, kit, book, reference_root, work):
    day, peak = BOARDS[board]
    ids = json.loads((HERE / "identity.json").read_bytes())
    circuit = json.loads((HERE / "four-games/results.json").read_bytes())
    assert circuit["passed"] and circuit["notebook"] == ids["candidate"] == sha256(book.read_bytes()).hexdigest()
    prior = reference_root / board
    with tarfile.open(HERE.parent / f"{board}.tar.xz") as archive:
        practice = json.load(archive.extractfile("practice.json"))
        assert practice["notebook_sha256"] == ids["parent"] and practice["practice_date"] == day
        assert practice["displayed_peak"]["score"] == peak and practice["steps"] == 2999
        assert archive.extractfile("turns.jsonl").read() == (prior / "turns.jsonl").read_bytes()
    work.mkdir(parents=True, exist_ok=True)
    slot = "detour-" + board
    run_path(str(QUAL / "run.py"))["run_job"](
        project, kit, work, "mac", slot, "candidate", {"candidate": book},
        day=day, prior=prior, expected_notebook=ids["candidate"])
    run_path(str(QUAL / "collect.py"))["collect"](work, work / "records", PACKER, [slot])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=BOARDS)
    for name in ("project", "kit", "book", "reference_root", "work"):
        parser.add_argument(name, type=lambda text: Path(text).resolve())
    play(**vars(parser.parse_args()))
