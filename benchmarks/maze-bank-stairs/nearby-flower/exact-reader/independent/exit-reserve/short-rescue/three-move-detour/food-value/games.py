"""Play or independently reconcile a first attempt on one registered exposed maze board."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
FRESH = HERE.parent / "fresh-boards"
CHECK = run_path(str(HERE.parents[1] / "qualification/check.py"))
QUAL = CHECK["QUALIFICATION"]
BOARDS = {"april-11": ("2026-04-11", "candidate", 6402), "june-08": ("2026-06-08", "parent", 1911)}


def play(board, project, kit, book, work, reference):
    day, role, _ = BOARDS[board]
    ids = json.loads((HERE / "identity.json").read_bytes())
    eligibility = json.loads((HERE / "results.json").read_bytes())
    assert eligibility["eligible_for_live_qualification"] and eligibility["notebooks"]["priced"] == ids["candidate"]
    assert sha256(book.read_bytes()).hexdigest() == ids["candidate"]
    with tarfile.open(FRESH / f"{board}-{role}.tar.xz") as archive:
        assert archive.extractfile("turns.jsonl").read() == (reference / "turns.jsonl").read_bytes()
    work.mkdir(parents=True, exist_ok=True)
    slot = board + "-priced"
    run_path(str(QUAL / "run.py"))["run_job"](
        project, kit, work, "mac", slot, "candidate", {"candidate": book}, day=day,
        prior=reference, expected_notebook=ids["candidate"])
    run_path(str(QUAL / "collect.py"))["collect"](
        work, work / "records", QUAL.parents[1] / "unfamiliar-paddle/pack.py", [slot])


def check(board, records):
    date, role, minimum = BOARDS[board]
    old_ids = run_path(str(FRESH / "pairs.py"))["identities"]()
    ids = json.loads((HERE / "identity.json").read_bytes())
    run = CHECK["PAIR"]["maze_run"]
    older = run(f"{board}-{role}", role, date, folder=FRESH, identities=old_ids, allow_first_floor_pair=True)
    newer = run(board + "-priced", "candidate", date, folder=records, allow_first_floor_pair=True,
                identities={"candidate": ids["candidate"], "candidate_agent": ids["agent_sha256"]})
    for game in (older, newer):
        CHECK["audit_game"](game)
    ref, old_rows, _, _ = older
    result, rows, _, job = newer
    assert ref["full_and_clean"] and ref["peak"]["score"] == minimum
    assert result["seed"] == ref["seed"] and result["opening_walls_sha256"] == ref["opening_walls_sha256"]
    passed = result["full_and_clean"] and result["game_seconds"] == 600 and result["peak"]["score"] >= minimum
    return dict(date=date, notebook=job["notebook"], reference=older[3]["notebook"], target=minimum,
                matched_pictures_and_actions=CHECK["matching_turns"](old_rows, rows),
                passed=passed, **{k: result[k] for k in ("game_seconds", "turn_count", "controls", "peak",
                                                         "first_life_peak", "full_and_clean", "opening_walls_sha256")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    start = commands.add_parser("play")
    start.add_argument("board", choices=BOARDS)
    for name in ("project", "kit", "book", "work", "reference"):
        start.add_argument(name, type=lambda x: Path(x).resolve())
    audit = commands.add_parser("check")
    audit.add_argument("board", choices=BOARDS)
    audit.add_argument("--records", type=Path, default=HERE)
    args = vars(parser.parse_args())
    if args.pop("mode") == "play":
        play(**args)
    else:
        print(json.dumps(check(**args), indent=2))
