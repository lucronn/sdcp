"""Check both fresh clocks against the retained November 28 game."""
from argparse import ArgumentParser
from collections import deque
import json
from pathlib import Path
import tarfile

from replay import HERE, source, read, restore_member
from check import neighbors


def snapshot(row):
    if row is None:
        return None
    board = row.get("maze_tiles") or ""
    at = board.find("@")
    return dict(frame=row["frame"], seconds=row["seconds"], position=at if at >= 0 else None,
                key=row.get("key"), jpeg=row["image_sha256"], **row["hud"])


def read_game(host, cache):
    rows, card, _, index = source(host, cache)
    selected = host == "selected"
    role = "parent" if selected else "trial"
    label = "ubuntu-nov28-parent" if selected else host + "-nov28"
    archive = restore_member(index["pairs"][label]["practice-records.tar.gz"], index, cache)
    with tarfile.open(archive) as files:
        audit = json.load(files.extractfile(role + "/audit.json"))
    assert audit["notebook"] == card["notebook"] and audit["seed"] == card["seed"]
    assert card["replies"] == 1199 and card["receipts"] == 1198
    return rows, card, audit["opening"]


def nearest_battery(row):
    """Measure the shortest walk to a visible battery without crossing the stairs."""
    board = row["maze_tiles"]
    start = board.index("@")
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        cell, distance = queue.popleft()
        if board[cell] == "b":
            return dict(cell=cell, steps=distance)
        for _, dest in neighbors(board, cell):
            if dest not in seen and board[dest] != ">":
                queue.append((dest, distance + 1))
                seen.add(dest)
    return None


def after_wait(rows, start):
    """End this attempt on depletion, even if the next picture already shows floor five."""
    first = rows[start]
    at = first["maze_tiles"].index("@")
    floor = first["hud"]["floor"]
    landing = battery = fourth = fifth = depleted = None
    first_view = None
    waits = []
    prev = first
    for row in rows[start + 1:]:
        hud = row.get("hud")
        if not hud:
            continue
        board = row.get("maze_tiles") or ""
        position = board.find("@")
        before = prev["hud"]
        prior = prev.get("maze_tiles") or ""
        if hud["floor"] == floor:
            if landing is None and (hud != first["hud"] or position != at):
                landing = row
            if position >= 0 and prior and prior[position] == "b" and battery is None:
                assert hud["battery"] == min(49, before["battery"] + 5)
                battery = row
            if position >= 0 and position == prior.find("@") and hud["battery"] == before["battery"] - 1:
                waits.append(snapshot(row))
        elif hud["floor"] == floor + 1 and fourth is None:
            fourth = row
        elif hud["floor"] == floor + 2 and fifth is None:
            fifth = row
        if hud["floor"] == floor + 2 and first_view is None and board.count("@") == board.count(">") == 1:
            first_view = dict(**snapshot(row), nearest_battery=nearest_battery(row))
        if hud["battery"] == 0:
            depleted = row
            break
        prev = row
    return dict(choice=snapshot(first), landing=snapshot(landing), refill=snapshot(battery), waits=waits,
                floor_four=snapshot(fourth), floor_five=snapshot(fifth), first_view=first_view, depleted=snapshot(depleted))


def compare(host, original, candidate, trace):
    old, baseline, opening = original
    new, card, second = candidate
    assert trace["host"] == host and trace["notebook"] == card["notebook"]
    assert trace["matched"] == card["replies"] and card["seed"] == baseline["seed"]
    assert all(opening[k] == second[k] for k in opening if host == "ubuntu" or k != "images")
    pairs = list(zip(old, new, strict=True))
    assert all(a["frame"] == b["frame"] for a, b in pairs)
    changed = next(i for i, (a, b) in enumerate(pairs)
                   if (a["tool"], a["params"]) != (b["tool"], b["params"]))
    shared = next((i for i, (a, b) in enumerate(pairs) if a["image_sha256"] != b["image_sha256"]), len(old))
    prefix = read(HERE / "prefix.json")
    expected, = prefix["changes"]
    assert changed == prefix["matched"] and (host != "ubuntu" or shared > changed)
    a, b = pairs[changed]
    assert a["hud"] == b["hud"] and a["maze_tiles"] == b["maze_tiles"]
    assert a["image_sha256"] == expected["jpeg"] and a["key"] == expected["proposed"] == "ArrowDown"
    assert b["key"] == expected["chosen"] == "ArrowRight" and b["maze_tiles"][expected["position"] + 1] == "#"
    assert trace["changes"][0] == dict(expected, jpeg=b["image_sha256"])
    attempt = after_wait(new, changed)
    start = attempt["choice"]
    landing = attempt["landing"]
    battery = attempt["refill"]
    fourth = attempt["floor_four"]
    fifth = attempt["floor_five"]
    checks = dict(wait=bool(landing and landing["position"] == start["position"] and
                            landing["battery"] == start["battery"] - 1 == 48),
                  full_refill=bool(battery and battery["battery"] == 49),
                  charge_saved=bool(fourth and fourth["battery"] >= 28),
                  alive=bool(fifth and fifth["battery"] > 0),
                  higher_score=card["peak"]["score"] > baseline["peak"]["score"])
    return dict(game=card, same_initial_moves=changed, same_initial_jpegs=shared,
                changes=trace["changes"], attempt=attempt, checks=checks, passed=all(checks.values()))


def review(selected, mac, ubuntu):
    original = read_game("selected", selected)
    assert original[1]["peak"]["score"] == 36
    old = after_wait(original[0], read(HERE / "prefix.json")["matched"])
    assert old["floor_four"]["battery"] == 27 and old["floor_five"]["battery"] == 0
    games = {name: read_game(name, folder) for name, folder in (("mac", mac), ("ubuntu", ubuntu))}
    reports = {name: compare(name, original, case, read(HERE / (name + "-trace.json")))
               for name, case in games.items()}
    pairs = list(zip(games["mac"][0], games["ubuntu"][0], strict=True))
    agreement = {key: sum(a.get(key) == b.get(key) for a, b in pairs)
                 for key in ("frame", "tool", "params", "hud", "maze_tiles", "image_sha256")}
    consistent = all(value == len(pairs) for key, value in agreement.items() if key != "image_sha256")
    return dict(selected=dict(game=original[1], attempt=old), **reports, agreement=agreement,
                passed=consistent and all(report["passed"] for report in reports.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("selected", "mac", "ubuntu"):
        cli.add_argument(arg, type=Path)
    if not __debug__:
        cli.error("Run with checks enabled")
    print(json.dumps(review(**vars(cli.parse_args())), indent=2))
