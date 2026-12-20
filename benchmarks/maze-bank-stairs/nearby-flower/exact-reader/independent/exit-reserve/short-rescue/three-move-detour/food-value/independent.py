"""Verify the independent board draw, run its matched pairs, and audit the original pictures."""
import argparse
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
CHECK = run_path(str(HERE.parents[1] / "qualification/check.py"))
SLOTS = ("december-11", "june-19")
HOLDOUT = "december-holdout"


def read(path):
    return json.loads(path.read_bytes())


def registration():
    ids = read(HERE / "identity.json")
    draw = read(HERE / "draw.json")
    words = [draw["source_commit"][:8], draw["source_commit"][8:16]]
    days = [(date(2026, 1, 1) + timedelta(days=int(w, 16) % 365)).isoformat() for w in words]
    assert draw["dates"] == days == ["2026-12-11", "2026-06-19"] and words == draw["words"]
    assert draw["notebook"] == ids["candidate"]
    for host in ("mac", "linux"):
        inventory = read(HERE / f"{host}-inventory.json")
        assert inventory["draw_commit"] == draw["source_commit"] and inventory["receipts"] > 0
        assert inventory["registered_dates"] == {day: [] for day in days}
    previous = CHECK["SCHEDULE"]["identities"]()
    return dict(parent=previous["parent"], parent_agent=previous["parent_agent"],
                candidate=ids["candidate"], candidate_agent=ids["agent_sha256"]), dict(zip(SLOTS, days, strict=True))


def play(board, project, kit, installed, candidate, work):
    ids, days = registration()
    assert all(sha256(book.read_bytes()).hexdigest() == ids[role]
               for book, role in ((installed, "parent"), (candidate, "candidate")))
    for exposed in ("april-11", "june-08"):
        receipt = read(HERE / f"{exposed}.json")
        assert receipt["passed"] and receipt["notebook"] == ids["candidate"]
    circuit = read(HERE / "circuits.json")
    assert circuit["passed"] and circuit["notebook"] == ids["candidate"] and circuit["delivered"] == 2384
    if board == HOLDOUT:
        for slot in SLOTS:
            paired = read(HERE / f"{slot}.json")
            assert paired["passed"] and paired["day"] == days[slot]
            for role in ("parent", "candidate"):
                job = read(HERE / f"{slot}-{role}.job.json")
                assert job["notebook"] == ids[role] and job["exit"] == 0
        days[board] = "2026-12-21"
    order = ("candidate", "parent") if board == SLOTS[1] else ("parent", "candidate")
    for role in order:
        slot = board + "-" + role
        if any((work / (slot + suffix)).exists() for suffix in ("", ".job.json", ".log")):
            raise FileExistsError(f"An attempt already exists for {slot}")
    CHECK["SCHEDULE"]["play"](board, project, kit, installed, candidate, work, ids=ids, day=days[board], order=order)


def audit(board, records):
    ids, days = registration()
    if board == HOLDOUT:
        days[board] = "2026-12-21"
    games = {}
    for role in ("parent", "candidate"):
        game = CHECK["PAIR"]["maze_run"](board + "-" + role, role, days[board], folder=records,
                                         identities=ids, allow_first_floor_pair=True)
        CHECK["audit_game"](game)
        games[role] = game
    report = CHECK["PAIR"]["compare_runs"](days[board], board == SLOTS[1], games["parent"], games["candidate"])
    report["passed"] = report["passed"] and all(
        g[0]["full_and_clean"] and g[0]["game_seconds"] == 600 for g in games.values())
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    start = commands.add_parser("play")
    start.add_argument("board", choices=(*SLOTS, HOLDOUT))
    for name in ("project", "kit", "installed", "candidate", "work"):
        start.add_argument(name, type=lambda s: Path(s).resolve())
    check = commands.add_parser("audit")
    check.add_argument("board", choices=(*SLOTS, HOLDOUT))
    check.add_argument("--records", type=Path, default=HERE)
    args = vars(parser.parse_args())
    if args.pop("mode") == "play":
        play(**args)
    else:
        print(json.dumps(audit(**args), indent=2))
