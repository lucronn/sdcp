"""Recount the original pictures, replay identities and first change in every pair."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json

from build_player import HERE, PARENT, SELECTED, read
from film import Camera, check, contents, history, row_times, same_color, score
from check_games import separated
from rotations import contiguous

ROLES = ("selected", "trial")


def drop_evidence(camera, event, clears):
    """Recalculate the clear in (row, column) coordinates from the original pixels."""
    frame = event["frame"]
    before = camera.cells(frame - 4)
    full = sorted(y for y, count in Counter(y for y, _ in before).items() if count == 10)
    assert full and any(frame - 4 < c["frame"] <= frame and c["rows"] == full for c in clears)
    shifted = {(r + sum(line > r for line in full), c): rgb
               for (r, c), rgb in before.items() if r not in full}
    assert sorted([c, r] for r, c in shifted) == event["pile"]
    current = camera.cells(frame)
    earlier = next(t for t in range(frame - 1, frame - 4, -1)
                   if camera.timeline[t] != camera.timeline[frame])
    entry = camera.cells(earlier)
    for cells in (current, entry):
        assert shifted.keys() <= cells.keys()
        assert all(same_color([color, cells[p]]) for p, color in shifted.items())
    top = entry.keys() - shifted.keys()
    piece = current.keys() - shifted.keys()
    assert len(top) == 4 and contiguous(top) and min(y for y, _ in top) == 0
    fall = min(y for y, _ in piece)
    assert fall in (1, 2) and piece == {(r + fall, c) for r, c in top}
    assert same_color([entry[p] for p in top] + [current[p] for p in piece])
    return dict(frame=frame, row_numbers=full, entry=earlier, drop=fall, pile_cells=len(shifted),
                entry_picture=camera.timeline[earlier], decision_picture=camera.timeline[frame])


def next_entry(camera, frame):
    """The next piece at the top confirms that the bar has settled."""
    previous = camera.timeline[frame]
    for tick in range(frame + 1, max(camera.timeline) + 1):
        key = camera.timeline[tick]
        if key == previous:
            continue
        previous = key
        board = camera.cells(tick)
        pile = separated(set(board))
        if pile:
            assert len(pile) in (4, 14) and contiguous(set(board) - pile)
            return dict(frame=tick, seconds=tick / 20, picture=key, fixed_cells=len(pile))
    raise ValueError("No later piece confirmed the landing")


def game(case, role, protocol, package, receipt, replay):
    path = HERE / f"{case}-{role}.tar.xz"
    data = score(path, package["notebook"], protocol["boards"][case]["salt"])
    assert data["archive_sha256"] == receipt["files"][path.name] == replay["archive"]
    assert data["source"] == package["agent"] and data["falling_blocks"] == protocol["modules"][role]
    assert data["replies"] == replay["replies"] and replay["differences"] == 0
    files = contents(path)
    rows = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    commands = [(turn["tool"], turn["params"]) for turn in rows]
    assert sha256(json.dumps(commands, sort_keys=True).encode()).hexdigest() == replay["reply_sha256"]
    turns = {turn["frame"]: turn for turn in rows}
    camera = Camera(files, history(files), turns, row_times(data),
                    (data["ending_pile"] or {}).get("pieces_placed"))
    data["recoveries"] = [drop_evidence(camera, event, data["clears"]) for event in replay["recoveries"]]
    return data, camera, commands


def results():
    protocol = read(HERE / "protocol.json")
    goals = protocol["goals"]
    run = read(HERE / "run.json")
    packages = {role: read(folder / "package.json") for role, folder in zip(ROLES, (SELECTED, HERE))}
    archive = {role: read(HERE / "controls" / f"original-{role}.json") for role in ROLES}
    live = {role: read(HERE / "controls" / f"live-{role}.json") for role in ROLES}
    for role, package in packages.items():
        assert archive[role]["notebook"] == live[role]["notebook"] == package["notebook"]
        assert archive[role]["modules"] == live[role]["modules"] == 29
    reference = archive["selected"]["games"]
    experimental = archive["trial"]["games"]
    assert set(reference) == set(experimental) == set("cefg")
    diagnostic = goals["diagnostic"]
    decision = goals["decision"]
    prior = experimental[diagnostic]
    assert prior["first"] == dict(frame=decision, recorded=["skip", {}],
                                  reply=["press_key", {"key": goals["first_command"]}])
    assert all(reference[k] == experimental[k] for k in reference if k != diagnostic)
    assert all(row["replies"] == 899 and not row["differences"] for row in reference.values())
    boards = {}
    for case in protocol["boards"]:
        receipt = run["artifacts"][case]
        assert receipt["verified_kit_files"] == 102
        assert receipt["tests"] == dict(parent=read(PARENT / "package.json")["installed_tests"],
                                         trial=packages["trial"]["installed_tests"])
        players = [game(case, role, protocol, packages[role], receipt, live[role]["games"][case])
                   for role in ROLES]
        (old, left, before), (new, right, after) = players
        changed = [i * 4 for i, pair in enumerate(zip(before, after, strict=True), 1) if pair[0] != pair[1]]
        first = changed[0] if changed else None
        boundary = first or max(left.timeline)
        equal = sum(left.timeline[t] == right.timeline[t] for t in range(1, boundary + 1))
        aligned = equal == boundary and (first is None or first in [r["frame"] for r in new["recoveries"]])
        boards[case] = dict(selected=old, trial=new, first_change=first, identical_through_change=aligned,
                            matching_pictures=equal, survived=(new["terminal"] or 3601) >= (old["terminal"] or 3601),
                            extra_rows=new["rows"] - old["rows"])
        if case == diagnostic:
            upright, resume = check(left, right)
            evidence = dict(frame=first, upright=upright, first_later_key=resume,
                            waits=(resume - decision) // 4, entry_selected=next_entry(left, decision),
                            entry_trial=next_entry(right, decision))
            evidence["seconds_saved"] = (evidence["entry_selected"]["frame"] -
                                         evidence["entry_trial"]["frame"]) / 20

    original = boards[diagnostic]
    fresh = {role: sum(boards[case][role]["rows"] for case in goals["fresh"]) for role in ROLES}
    runs = [pair[role] for pair in boards.values() for role in ROLES]
    checks = dict(
        delivery_and_clears=all(not g["failures"] and g["replies"] == goals["replies"]
                                and g["receipts"] == goals["receipts"] for g in runs),
        starts=all(b["selected"]["opening"] == b["trial"]["opening"]
                   and b["selected"]["seed"] == b["trial"]["seed"] for b in boards.values()),
        seeds=len({b["selected"]["seed"] for b in boards.values()}) == len(boards),
        paired=all(b["identical_through_change"] for b in boards.values()),
        survival=all(b["survived"] for b in boards.values()),
        known=original["first_change"] == decision and evidence["waits"] == goals["required_wait"]
              and original["trial"]["recoveries"][0]["frame"] == decision
              and any(c["frame"] == goals["clear_frame"] for c in original["trial"]["clears"]),
        earlier=evidence["seconds_saved"] > 0,
        gain=original["extra_rows"] >= goals["minimum_gain"],
        fresh=fresh["trial"] - fresh["selected"] >= goals["minimum_fresh_gain"],
    )
    return dict(selected=packages["selected"]["notebook"], trial=packages["trial"]["notebook"],
                passed=all(checks.values()), checks=checks, diagnostic=evidence, fresh=fresh, boards=boards)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Run with assertions enabled")
    args = cli.parse_args()
    report = results()
    if args.check:
        assert json.loads(json.dumps(report, allow_nan=False)) == read(HERE / "results.json")
        print(report["passed"], report["checks"])
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
