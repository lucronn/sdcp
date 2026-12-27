"""Compare the first eight pairs from the two complete public notebooks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from build_player import digest, read
from results import ending_after_clear, recording, score, witness

ROLES = ("selected", "trial")


def inspect_game(case, role, protocol, receipts, reference):
    folder = ROOT.parents[1] / protocol[role]
    package = read(folder / "package.json")
    assert package["notebook"] == reference["notebook"] and reference["modules"] == 29
    path = ROOT / f"{case}-{role}.tar.xz"
    stage = receipts["stages"][role]
    assert all(stage[key] == package[key] for key in ("notebook", "agent", "source"))
    assert stage["verified_files"] == 102
    replay = reference["games"][case]
    assert not replay["changes"]
    assert digest(path) == replay["archive"] == receipts["files"][path.name]
    game = score(path, package["notebook"], protocol["boards"][case]["salt"])
    assert game["source"] == package["agent"]
    assert game["falling_blocks"] == protocol["modules"][role]
    assert game["archive_sha256"] == replay["archive"] and game["replies"] == replay["replies"]
    camera = recording(path)
    actions = [(t["tool"], t["params"]) for t in camera.turns]
    assert sha256(json.dumps(actions, sort_keys=True).encode()).hexdigest() == replay["reply_sha256"]
    if game["ending_pile"] is None:
        game["ending_pile"] = ending_after_clear(camera, game)
    game["restores"] = [witness(camera, frame) for frame in replay["restores"]]
    game["maximum_reply_ms"] = max(t["relay_ms"] for t in camera.turns)
    return game, camera, actions


def pair(case, protocol, receipts, replays):
    (old, left, before), (new, right, after) = (
        inspect_game(case, role, protocol, receipts, replays[role]) for role in ROLES
    )
    assert left.seed == right.seed == old["seed"] == new["seed"]
    assert old["opening"] == new["opening"]
    first = next((4 * i for i, actions in enumerate(zip(before, after, strict=True), 1)
                  if actions[0] != actions[1]), None)
    assert left.timeline.keys() == right.timeline.keys()
    assert all(left.timeline[t] == right.timeline[t] for t in range(1, (first or len(left.timeline)) + 1))
    return dict(selected=old, trial=new, first_change=first, extra_rows=new["rows"] - old["rows"],
                survived=(new["terminal"] or 3601) >= (old["terminal"] or 3601))


def totals(boards, role):
    games = [pair[role] for pair in boards.values()]
    count = sum(g["ending_pile"]["pieces_placed"] for g in games) if all(g["ending_pile"] for g in games) else None
    return dict(rows=sum(g["rows"] for g in games), placements=count,
                restores=sum(len(g["restores"]) for g in games))


def assess():
    protocol = read(ROOT / "protocol.json")
    goals = protocol["goals"]
    run = read(ROOT / "run.json")
    replays = {role: read(ROOT / f"live-{role}.json") for role in ROLES}
    cases = protocol["boards"].keys()
    assert run["attempt"] == 1 and len(cases) == goals["pairs"] == 8
    assert cases == run["artifacts"].keys()
    assert all(report["games"].keys() == cases for report in replays.values())
    boards = {case: pair(case, protocol, run["artifacts"][case], replays) for case in cases}
    games = [p[role] for p in boards.values() for role in ROLES]
    overall = {role: totals(boards, role) for role in ROLES}
    old, new = overall["selected"], overall["trial"]
    minimum = goals["minimum_gain"]
    complete = all(player["placements"] is not None for player in overall.values())
    assert minimum["strictly_better_in_at_least_one"] is True
    checks = dict(
        distinct_seeds=len({g["seed"] for g in games}) == len(cases),
        delivery=all(g["delivery"] and not g["failures"] and g["replies"] == goals["replies"]
                     and g["receipts"] == goals["receipts"] and g["pictures"] == goals["pictures"]
                     and g["pictured_rows"] == g["rows"] for g in games),
        survival=all(p["survived"] for p in boards.values()),
        rows=new["rows"] - old["rows"] >= minimum["rows"],
        placements=complete and new["placements"] - old["placements"] >= minimum["placements"],
        improvement=new["rows"] > old["rows"] or (complete and new["placements"] > old["placements"]),
    )
    verified = {key: sum(g[key] for g in games) for key in ("replies", "receipts", "pictures")}
    return dict(selected=replays["selected"]["notebook"], trial=replays["trial"]["notebook"],
                counts=overall, evidence=verified, checks=checks, passed=all(checks.values()), boards=boards)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Use assertions to compare the two releases")
    args = cli.parse_args()
    result = assess()
    if args.check:
        assert read(ROOT / "results.json") == json.loads(json.dumps(result, allow_nan=False))
        print(result["checks"], result["counts"], result["evidence"])
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
