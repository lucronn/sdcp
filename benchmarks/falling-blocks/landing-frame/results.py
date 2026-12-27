"""Independently check every paired delivery and read the first changed entry."""
from argparse import ArgumentParser
from hashlib import sha256
import json

from build_player import HERE, SELECTED, read
from measure_entry import entry, recording
from score import score


ROLES = ("selected", "trial")


def checked_game(case, role, settings, receipt, report):
    path = HERE / f"{case}-{role}.tar.xz"
    package = read((HERE if role == "trial" else SELECTED) / "package.json")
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
    assert len(set(replay["taps"])) == len(replay["taps"])
    events = [entry(camera, frame) for frame in replay["taps"]]
    assert all(event["role"] == role == "trial" for event in events)
    result["maximum_reply_ms"] = max(t["relay_ms"] for t in camera.turns)
    result["taps"] = events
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
    comparison = None
    if first is not None:
        before = entry(left, first)
        after = new["taps"][0]
        assert before["role"] == "selected" and after["frame"] == first
        saving = None
        if not before["clock_ended"] and not after["clock_ended"]:
            assert before["piece_row_column"] == after["piece_row_column"]
            saving = (before["full_frame"] - after["full_frame"]) / 20
        comparison = dict(selected=before, trial=after, seconds_saved=saving)
    else:
        assert not new["taps"]
    return dict(selected=old, trial=new, identical_pictures_through=boundary,
                first_change=first, first_entry=comparison, extra_rows=new["rows"] - old["rows"],
                faster=bool(comparison and (comparison["seconds_saved"] or 0) > 0),
                survived=(new["terminal"] or 3601) >= (old["terminal"] or 3601))


def totals(pairs):
    counts = {}
    for role in ROLES:
        games = [pair[role] for pair in pairs]
        endings = [game["ending_pile"] for game in games]
        pieces = sum(end["pieces_placed"] for end in endings) if all(endings) else None
        counts[role] = dict(rows=sum(r["rows"] for r in games), pieces=pieces,
                            taps=sum(len(r["taps"]) for r in games))
    counts["earlier_reveals"] = sum(p["faster"] for p in pairs)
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
        original=known["first_change"] == goals["frame"] and known["faster"]
                 and known["first_entry"]["selected"]["full_frame"] == goals["full_frame"],
        fresh_reveal=fresh["earlier_reveals"] >= goals["minimum_faster"],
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
