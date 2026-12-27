"""Recount the first games and check the move that first separated each pair."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from score import PLACEMENT, contents, score
from check_games import history

sys.path.insert(0, str(PLACEMENT / "double-descent"))
from measure_drops import compare
from rotations import poses

sys.path.insert(0, str(PLACEMENT / "last-column"))
from verify import opening_poses

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = BENCH / "maze-reserves/harvest-step"
ROLES = ("selected", "trial")


def read(path):
    return json.loads(path.read_bytes())


def opening(archive):
    files = contents(archive)
    turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    by_frame = {t["frame"]: t for t in turns}
    timeline = history(files)
    size = read(PLACEMENT / "last-column/protocol.json")["info"]["viewport"]
    seen = poses(files, timeline, size)
    opening_poses(files, timeline, seen, size)
    return by_frame, timeline, seen


def row_times(game):
    return [event["frame"] for event in game["clears"] if event["verified"] for _ in event["rows"]]


def results(folder):
    protocol = read(HERE / "protocol.json")
    pins = {role: read(path / "package.json") for role, path in zip(ROLES, (SELECTED, HERE))}
    assert pins["trial"]["parent"] == pins["selected"]["source"]
    boards = {}
    for case, setting in protocol["boards"].items():
        archives = {r: folder / f"{case}-{r}.tar.xz" for r in ROLES}
        pair = {}
        for role, path in archives.items():
            record = score(path, pins[role]["notebook"], setting["salt"])
            assert record["falling_blocks"] == protocol["modules"][role]
            assert record["source"] == pins[role]["agent"]
            pair[role] = record
        a, b = pair.values()
        fork = compare(*(opening(path) for path in archives.values()))
        leads = [(a_tick - b_tick) / 20 for a_tick, b_tick in zip(row_times(a), row_times(b))]
        boards[case] = dict(
            seconds_ahead_by_clear_number=leads,
            games=pair, first_difference=fork, extra_rows=b["rows"] - a["rows"],
            matching_start=a["opening"] == b["opening"] and a["seed"] == b["seed"],
            survived=(b["terminal"] or 3601) >= (a["terminal"] or 3601),
        )
    totals = {r: sum(b["games"][r]["rows"] for b in boards.values()) for r in ROLES}
    goals = protocol["goals"]
    checks = dict(
        two_seeds=len({v["games"]["selected"]["seed"] for v in boards.values()}) == 2,
        starts=all(b["matching_start"] for b in boards.values()),
        delivery_and_clears=all(not g["failures"] for b in boards.values() for g in b["games"].values()),
        faster=any(b["first_difference"]["both_taps_seen"] for b in boards.values()),
        survival=all(b["survived"] for b in boards.values()),
        per_board=all(b["extra_rows"] >= -goals["fewer_rows_allowed_per_board"] for b in boards.values()),
        total=totals["trial"] - totals["selected"] >= goals["extra_rows_total"],
    )
    return dict(total_rows=totals, checks=checks, passed=all(checks.values()), boards=boards)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", nargs="?", type=Path, default=HERE)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report = results(args.folder)
    if args.check:
        assert json.loads(json.dumps(report)) == read(HERE / "results.json")
        print(report["total_rows"], report["checks"])
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
