"""Score the first seven pairs and separate the known mistake from fresh boards."""
from argparse import ArgumentParser
from hashlib import sha256
import json

from install import EARLY, HERE, read
from make import PREVIOUS, RELEASE
from visibility import acknowledged, recording
from score import score
from shift_film import SIDES, camera, landing


def command(turn):
    return [turn["tool"], turn["params"]]


def first_change(case, games, controls):
    players = ("combined", "trial")
    paths = [HERE / f"{case}-{role}.tar.xz" for role in players]
    old, new = map(recording, paths)
    for role, source in zip(players, (old, new)):
        games[role]["sideways_presses"] = sum(t["key"] in SIDES for t in source.turns)
    changes = [i for i, (a, b) in enumerate(zip(old.turns, new.turns, strict=True))
               if command(a) != command(b)]
    if not changes:
        return dict(frame=None, matched=old.timeline == new.timeline, correction=False)
    i = changes[0]
    frame = old.turns[i]["frame"]
    events = [controls[f"{case}-{role}"]["events"] for role in players]
    old_key = old.turns[i]["key"]
    same_history = all(old.timeline[t] == new.timeline[t] for t in range(1, frame + 1))
    valid = (
        same_history and 0 < i < len(old.turns) - 1
        and old_key in SIDES and old.turns[i-1]["key"] == old_key
        and command(new.turns[i]) == ["skip", {}]
        and all(acknowledged(c.turns[j], c.turns[j+1]) for c in (old, new) for j in (i-1, i))
        and all(rows and rows[0]["frame"] == frame for rows in events)
    )
    change = dict(frame=frame, matched=valid, correction=False, same_history=same_history,
                  old=command(old.turns[i]), trial=command(new.turns[i]))
    if not valid:
        return change

    before, after = (rows[0] for rows in events)
    assert all(before[k] == after[k] for k in ("key", "current", "target", "drop", "picture"))
    change.update(current=before["current"], target=before["target"],
                  correction=(before["shift_at_50ms"] == after["shift_at_50ms"] == 1
                              and before["shift_at_250ms"] == 2 and after["shift_at_250ms"] == 1))
    for role, cam, event in zip(players, (old, new), (before, after)):
        change[role] = dict(
            at_50ms=event["shift_at_50ms"], at_250ms=event["shift_at_250ms"],
            pictures={str(t): cam.timeline.get(t) for t in (frame-4, frame, frame+1, frame+5)},
            receipt=cam.turns[i+1]["previous"],
        )
    if case == "c":
        reference = recording(EARLY / "c-combined.tar.xz")
        change["same_as_archive"] = all(reference.timeline[t] == old.timeline[t]
                                        for t in range(1, frame + 1))
        if frame == 852 and change["same_as_archive"]:
            for role, path in zip(players, paths):
                cam = camera(path, games[role])
                end = landing(cam)
                if end is not None:
                    tick, column = end
                    change[role]["entry_after_landing"] = tick
                    change[role]["landed_column_from_one"] = column
                    change[role]["sideways_presses"] = sum(
                        r["key"] in SIDES for t, r in cam.turns.items() if frame-4 <= t < tick
                    )
    return change


def compare():
    pins = {
        "selected": read(RELEASE / "package.json"),
        "descent": read(PREVIOUS / "package.json"),
        "combined": read(EARLY / "packages.json")["combined"],
        "trial": read(HERE / "package.json"),
    }
    assert all(pins[b]["parent"] == pins[a]["source"]
               for a, b in zip(pins, list(pins)[1:]))
    protocol = read(HERE / "protocol.json")
    goals = protocol["goals"]
    fresh = goals["fresh"]
    controls = read(HERE / "controls.json")["games"]
    artifacts = read(HERE / "run.json")["artifacts"]
    games, first = {}, {}
    for case, settings in protocol["boards"].items():
        results = {}
        for role in settings["shift"] + settings.get("reference", []):
            group = "shift" if role in settings["shift"] else "reference"
            path = HERE / f"{case}-{role}.tar.xz"
            receipt = artifacts[f"board-{case}-{group}"]
            log = controls[f"{case}-{role}"]
            assert sha256(path.read_bytes()).hexdigest() == receipt["files"][path.name]
            result = score(path, pins[role]["notebook"], settings["salt"])
            assert result["archive_sha256"] == log["archive_sha256"]
            assert result["replies"] == log["replies"] and result["source"] == pins[role]["agent"]
            assert result["falling_blocks"] == protocol["modules"][role]
            result["shift"] = {k: log[k] for k in ("opportunities", "at_target", "overshoots")}
            results[role] = result
        games[case] = results
        first[case] = first_change(case, results, controls)

    totals = {role: sum(games[c][role]["rows"] for c in fresh) for role in pins}
    recorded = [r for board in games.values() for r in board.values()]
    known = first[goals["diagnostic"]]
    checks = dict(
        delivery_and_rows=all(not g["failures"] and g["replies"] == goals["required_replies_per_game"]
                              and g["receipts"] == goals["required_receipts_per_game"] for g in recorded),
        distinct_seeds=len({board["trial"]["seed"] for board in games.values()}) == len(games),
        starts=all(g["opening"] == board["trial"]["opening"] for board in games.values()
                   for g in board.values()),
        known=(known["frame"] == goals["first_repeat_frame"] and known.get("same_as_archive") is True
               and known["correction"] and known["old"] == ["press_key", {"key": "ArrowLeft"}]),
        matched=all(record["matched"] for record in first.values()),
        fresh_correction=sum(first[c]["correction"] for c in fresh) >= goals["minimum_fresh_matched_corrections"],
        overshoots=sum(b["trial"]["shift"]["overshoots"] for b in games.values())
                   <= goals["maximum_overshoots_after_wait"],
        per_board=all(games[c]["trial"]["rows"] - games[c]["selected"]["rows"]
                      >= goals["minimum_per_board_change_vs_selected"] for c in fresh),
        survival=all((board["trial"]["terminal"] or 3601) >= (g["terminal"] or 3601)
                     for board in games.values() for g in board.values()),
    )
    for role in ("selected", "descent", "combined"):
        checks["gain_over_" + role] = totals["trial"] - totals[role] >= goals["total_gain_over_" + role]
    return dict(rows=totals, passed=all(checks.values()), checks=checks, first=first, games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = compare()
    if args.check:
        assert json.loads(json.dumps(report)) == read(HERE / "results.json")
        print(report["rows"], report["checks"])
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
