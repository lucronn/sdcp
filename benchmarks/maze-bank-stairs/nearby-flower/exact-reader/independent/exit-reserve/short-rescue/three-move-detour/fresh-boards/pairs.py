"""Run and verify the two registered comparisons with the frozen detour notebook."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parent
QUAL = TRIAL.parent / "qualification"
SHARED = run_path(str(QUAL / "games.py"))
BOARDS = ("april-11", "june-08")


def read(path):
    return json.loads(path.read_bytes())


def identities():
    earlier = SHARED["identities"]()
    repair = read(TRIAL / "identity.json")
    return dict(parent=earlier["parent"], parent_agent=earlier["parent_agent"],
                candidate=repair["candidate"], candidate_agent=repair["agent_sha256"])


def qualify():
    ids = identities()
    circuit = read(TRIAL / "four-games/results.json")
    assert circuit["passed"] and circuit["delivered"] == circuit["scheduled"] == 2384
    assert (circuit["installed"], circuit["notebook"]) == (ids["parent"], ids["candidate"])
    targets = {"april-17": 352, "april-24": 10320, "september-16": 1632,
               "july": 4266, "november": 3692, "june": 9828}
    for board, score in targets.items():
        directory = TRIAL if board in ("april-17", "april-24", "september-16") else TRIAL / "remaining-known"
        card = read(directory / f"{board}.json")
        assert card["passed"] and card["notebook"] == ids["candidate"]
        assert card["delivered"] == 2999 and card["full_and_clean"] and card["game_seconds"] == 600
        assert card["pictured_peak"]["score"] >= score
        if board == "july":
            assert card["first_life_floor_50"]["passed"]
    draw = read(TRIAL.parent / "next-boards.json")
    assert draw["dates"] == [SHARED["BOARDS"][board][0] for board in BOARDS]
    for host in ("mac", "linux"):
        archive = read(HERE / f"{host}-inventory.json")
        assert archive["draw_commit"] == draw["source_commit"]
        assert archive["registered_dates"] == {day: [] for day in draw["dates"]}
    return ids


def play(board, project, kit, installed, candidate, work):
    ids = qualify()
    for book, role in ((installed, "parent"), (candidate, "candidate")):
        if sha256(book.read_bytes()).hexdigest() != ids[role]:
            raise ValueError(f"Wrong notebook for {role}")
    for role in SHARED["roles"](board):
        for path in (work / f"{board}-{role}", work / f"{board}-{role}.job.json", work / f"{board}-{role}.log"):
            if path.exists():
                raise FileExistsError(path)
    SHARED["play"](board, project, kit, installed, candidate, work, ids=ids)


def check(board, records):
    verifier = run_path(str(QUAL / "check.py"))
    report = verifier["compare"](board, records, ids=identities(), include_attempts=True)
    report["passed"] = report["passed"] and report["candidate"]["game_seconds"] == 600
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    start = commands.add_parser("play")
    start.add_argument("board", choices=BOARDS)
    for name in ("project", "kit", "installed", "candidate", "work"):
        start.add_argument(name, type=lambda value: Path(value).resolve())
    inspect = commands.add_parser("check")
    inspect.add_argument("board", choices=BOARDS)
    inspect.add_argument("--records", type=Path, default=HERE)
    args = parser.parse_args()
    if args.mode == "play":
        play(args.board, args.project, args.kit, args.installed, args.candidate, args.work)
    else:
        print(json.dumps(check(args.board, args.records), indent=2))
