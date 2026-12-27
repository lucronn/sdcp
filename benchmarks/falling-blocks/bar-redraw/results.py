"""Independently check every paired delivery and follow a bar through a redraw."""
from argparse import ArgumentParser
from hashlib import sha256
import json

from build_player import HERE, BASE, read
from measure_bar import comparison, recording, witness
from score import score


ROLES = ("selected", "trial")


def checked_game(case, role, settings, receipt, report):
    path = HERE / f"{case}-{role}.tar.xz"
    package = read((HERE if role == "trial" else BASE) / "package.json")
    assert report["notebook"] == package["notebook"] and report["modules"] == 29
    replay = report["games"][case]
    assert not replay["changes"]
    salt = settings["boards"][case]["salt"]
    result = score(path, package["notebook"], salt)
    assert result["archive_sha256"] == replay["archive"] == receipt["files"][path.name]
    assert result["source"] == package["agent"]
    assert result["falling_blocks"] == settings["modules"][role]
    assert result["replies"] == replay["replies"] == settings["goals"]["replies"]
    camera = recording(path)
    replies = [(row["tool"], row["params"]) for row in camera.turns]
    stream = json.dumps(replies, sort_keys=True).encode()
    assert sha256(stream).hexdigest() == replay["reply_sha256"]
    assert len(set(replay["restores"])) == len(replay["restores"])
    events = [witness(camera, frame) for frame in replay["restores"]]
    assert role == "trial" or not events
    result["maximum_reply_ms"] = max(t["relay_ms"] for t in camera.turns)
    result["restores"] = events
    return result, camera, replies


def pair(case, settings, receipt, reports):
    players = [checked_game(case, role, settings, receipt, reports[role]) for role in ROLES]
    (old, left, original), (new, right, updated) = players
    assert left.seed == right.seed == old["seed"] == new["seed"]
    assert old["opening"] == new["opening"]
    first = next((i * 4 for i, actions in enumerate(zip(original, updated, strict=True), 1)
                  if actions[0] != actions[1]), None)
    boundary = first or len(left.timeline)
    assert all(left.timeline[t] == right.timeline[t] for t in range(1, boundary + 1))
    bar = None
    goals = settings["goals"]
    if case == goals["diagnostic"]:
        bar = comparison(left, right, goals["frame"])
        if bar["passed"]:
            verify_redrawn_clear(new, bar["clear"])
    return dict(selected=old, trial=new, first_change=first, bar=bar,
                extra_rows=new["rows"] - old["rows"],
                survived=(new["terminal"] or 3601) >= (old["terminal"] or 3601))


def verify_redrawn_clear(game, clear):
    """The general counter anchors at row zero, sometimes on the incomplete picture."""
    frame = clear["frame"]
    event, = [c for c in game["clears"] if c["frame"] == frame]
    if event["verified"]:
        assert event["rows"] == clear["rows"]
        return
    assert frame in game["unresolved_clears"] and clear["verified"]
    game["clears"][game["clears"].index(event)] = dict(clear, initial_check=event)
    game["rows"] += len(clear["rows"])
    game["unresolved_clears"].remove(frame)
    if not game["unresolved_clears"] and game["rows"] == game["pictured_rows"]:
        game["failures"].remove("unverified_clears")


def totals(pairs):
    counts = {}
    for role in ROLES:
        games = [pair[role] for pair in pairs]
        endings = [game["ending_pile"] for game in games]
        pieces = sum(end["pieces_placed"] for end in endings) if all(endings) else None
        counts[role] = dict(rows=sum(r["rows"] for r in games), pieces=pieces,
                            restores=sum(len(r["restores"]) for r in games))
    return counts


def assess():
    protocol = read(HERE / "protocol.json")
    goals = protocol["goals"]
    run = read(HERE / "run.json")
    replays = {role: read(HERE / "controls" / f"live-{role}.json") for role in ROLES}
    cases = set(protocol["boards"])
    assert cases == set(run["artifacts"]) == {goals["diagnostic"], *goals["fresh"]}
    assert all(set(report["games"]) == cases for report in replays.values())
    assert run["attempt"] == 1 and len(set(goals["fresh"])) == len(cases) - 1
    boards = {}
    for case, receipt in sorted(run["artifacts"].items()):
        assert receipt["verified_kit_files"] == 102
        assert receipt["tests"]["trial"] == read(HERE / "package.json")["installed_tests"]
        boards[case] = pair(case, protocol, receipt, replays)
    known = boards[goals["diagnostic"]]
    fresh = totals([boards[case] for case in goals["fresh"]])
    games = [p[role] for p in boards.values() for role in ROLES]
    checks = dict(
        delivery_and_clears=all(not g["failures"] and g["receipts"] == goals["receipts"]
                                and g["pictures"] == 3596 for g in games),
        seeds=len({p["trial"]["seed"] for p in boards.values()}) == len(boards),
        survival=all(p["survived"] for p in boards.values()),
        original=known["first_change"] == goals["frame"] and known["both_taps_seen"],
        fresh_motion=fresh["visible_pairs"] >= goals["minimum_restores"],
        fresh_pieces=(fresh["trial"]["pieces"] is not None and fresh["selected"]["pieces"] is not None
                      and fresh["trial"]["pieces"] - fresh["selected"]["pieces"] >= goals["minimum_piece_gain"]),
        fresh_gain=fresh["trial"]["rows"] - fresh["selected"]["rows"] >= goals["minimum_fresh_gain"],
    )
    evidence = {key: sum(g[key] for g in games) for key in ("replies", "receipts", "pictures")}
    evidence["maximum_reply_ms"] = max(g["maximum_reply_ms"] for g in games)
    return dict(selected=replays["selected"]["notebook"], trial=replays["trial"]["notebook"],
                checks=checks, passed=all(checks.values()), fresh=fresh, totals=evidence, boards=boards)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Run with assertions enabled")
    result = assess()
    if cli.parse_args().check:
        # The row checker uses coordinate tuples. JSON stores them as arrays.
        assert read(HERE / "results.json") == json.loads(json.dumps(result, allow_nan=False))
        print(result["checks"], result["fresh"], result["totals"])
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
