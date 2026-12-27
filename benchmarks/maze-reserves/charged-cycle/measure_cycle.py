"""Verify four high-charge comparisons on their original Ubuntu practice recordings."""
import json

from check_cycle import HERE, PREVIOUS, OFFSETS, inspect, observe, paid_step, position, read
from check_return_series import first_attempt, witnessed
from fresh import compare_pair, load_case, measure_boards, run_series


def landing(rows, event, previous):
    detail = inspect(rows, event)
    index = event["frame"] // 4 - 1
    order, wait, after = rows[index:index+3]
    assert not any(row["key"] == "r" for row in rows[:index])
    assert order["key"] == event["chosen"] and wait["tool"] == "skip"
    room = str.maketrans("@f", "..")
    layout = order["maze_tiles"].translate(room)
    assert all(row["maze_tiles"].translate(room) == layout for row in rows[index-8:index+2])
    assert all(row["tool"] == "skip" for row in rows[index-7:index:2])
    assert witnessed(order, wait) and witnessed(wait, after)
    assert wait["hud"] == order["hud"] and position(order) == position(wait)
    assert after["frame"] == order["frame"] + 8
    path = event["path"]
    assert len(path) == 5 and path[-1] == position(order)
    primary = path[0] == path[2] == path[4] and path[1] == path[3]
    if not primary:
        assert previous and previous["frame"] == order["frame"] - 8
        assert previous["steps_left"] == 2 and event["steps_left"] == 1
        assert previous["destination"] == position(order)
    destination = position(order) + OFFSETS[order["key"]]
    assert abs(destination % 30 - position(order) % 30) <= 1
    crossing = destination == event["stairs"]
    assert (event["steps_left"] == 1) == crossing
    if crossing:
        floor = detail["floor"] + 1
        assert order["maze_tiles"][destination] == ">" and position(after) >= 0
        assert after["hud"] == dict(floor=floor, nutrients=detail["food"], score=floor*detail["food"],
                                     battery=detail["charge"] - 1)
    else:
        assert paid_step(rows, index)
    return dict(detail, follow_up=not primary, destination=destination, crossed=crossing,
                landed=after["frame"], landing_jpeg=after["image_sha256"], counters=after["hud"])


def first_floor(rows):
    """Follow the first visit to the December 9 battery through the first floor change."""
    start = 128 // 4 - 1
    pickup = rows[start]
    assert pickup["frame"] == 128 and position(pickup) == 402
    assert pickup["hud"] == dict(floor=1, nutrients=2, battery=49, score=2)
    assert rows[start-2]["maze_tiles"][402] == "b"
    stop = next(i for i in range(start+1, len(rows)) if (rows[i].get("hud") or {}).get("floor") == 2)
    arrival = rows[stop]
    commands = []
    for i in range(start, stop):
        row = rows[i]
        assert witnessed(row, rows[i+1])
        if row["tool"] != "skip":
            assert row["key"] in OFFSETS
            commands.append(row["key"])
    assert position(rows[stop-2]) + OFFSETS[rows[stop-2]["key"]] == pickup["maze_tiles"].index(">")
    assert arrival["hud"]["battery"] == rows[stop-2]["hud"]["battery"] - 1
    assert arrival["hud"]["nutrients"] == rows[stop-2]["hud"]["nutrients"]
    if arrival["hud"]["nutrients"] == 2 and arrival["hud"]["battery"] == 49 - len(commands):
        assert all(paid_step(rows, i) for i in range(start, stop-2) if rows[i]["tool"] != "skip")
    return dict(start=pickup["frame"], arrival=arrival["frame"], arrival_jpeg=arrival["image_sha256"],
                moves=len(commands), keys=commands, seconds=(arrival["frame"]-pickup["frame"])/20,
                charge=arrival["hud"]["battery"], food=arrival["hud"]["nutrients"])


def floor_three(rows, walk):
    """Check the food gained after floor two and the first depletion on December 9."""
    start = walk["arrival"] // 4 - 1
    stop = next(i for i, r in enumerate(rows) if r["key"] == "r")
    third = next(i for i in range(start, stop) if rows[i]["hud"]["floor"] == 3)
    arrival, empty = rows[third], rows[stop]
    assert position(arrival) >= 0 and empty["hud"]["battery"] == 0
    assert empty["hud"]["floor"] == 3 and rows[third-2]["hud"]["floor"] == 2
    stair = position(rows[third-2]) + OFFSETS[rows[third-2]["key"]]
    assert rows[third-2]["maze_tiles"][stair] == ">"
    pickups = []
    for i in range(start+1, stop+1):
        previous, row = rows[i-1], rows[i]
        assert witnessed(previous, row)
        before, after = previous["hud"], row["hud"]
        if before["nutrients"] == after["nutrients"]:
            continue
        assert before["floor"] == after["floor"] == 2
        assert before["nutrients"] + 1 == after["nutrients"]
        assert before["battery"] + 10 == after["battery"]
        strike = rows[i-2]
        target = position(strike) + OFFSETS[strike["key"]]
        assert strike["maze_tiles"][target] == "f"
        pickups.append(row["frame"])
    assert walk["food"] + len(pickups) == arrival["hud"]["nutrients"]
    return dict(frame=arrival["frame"], seconds=arrival["seconds"], hud=arrival["hud"],
                jpeg=arrival["image_sha256"], flowers=pickups, depleted=empty["frame"])


def opening_attempt(rows):
    attempt = first_attempt(rows)
    return dict(end_floor=attempt["floor"], charge_at_entry=attempt["entry_charge"],
                depleted=attempt["depleted"], repeats=sum(t["paid_again"] for t in attempt["returns"]),
                longest_walk=attempt["longest_walk"])


def compare(selected, trial, events):
    pair = compare_pair(selected, trial, events)
    original, new = selected[0], trial[0]
    first = pair["first_change"]
    common = first["frame"] // 4 if first else len(original)
    assert all(a.get("maze_tiles") == b.get("maze_tiles") and a.get("hud") == b.get("hud")
               for a, b in zip(original[:common], new[:common], strict=True))
    changes = []
    for event in events:
        changes.append(landing(new, event, changes[-1] if changes else None))
    assert bool(changes) == bool(first)
    if changes:
        assert changes[0]["frame"] == first["frame"]
    return dict(pair, changes=changes, first_attempt=dict(selected=opening_attempt(original),
                                                       trial=opening_attempt(new)))


def results(cache, plan, index, replays):
    assert list(plan["days"]) == ["dec07", "dec08", "dec09", "dec10"]
    prior = read(HERE / plan["baseline"])
    assert index["baseline_run"] == prior["run"] and index["attempts"] == 1
    before = read(PREVIOUS / "series-results.json")
    predictions = read(HERE / "original.json")
    report = measure_boards(cache, plan, index, replays, HERE, compare)
    boards = report["boards"]
    for day, pair in boards.items():
        for role in ("parent", "trial"):
            label = f"ubuntu-{day}-{role}"
            stage = index["installations"][label]
            assert stage["kit_files"] == 102 and stage["attempt"] == 1
            assert stage["tests"] == read(HERE / plan[role + "_package"])["installed_tests"]
            assert index["jobs"][f"play ({day}, {role})"] == "success"
            if role == "parent":
                assert index["pairs"][label] == prior["pairs"][label]
                assert all(index["files"][name] == prior["files"][name] for name in index["pairs"][label].values())
        assert pair["selected"] == before["boards"][day]["selected"]
        expected = predictions[day]
        assert expected["camera_sha256"] == replays["parent"][day]["camera_sha256"]
        if pair["first_change"]:
            first = pair["first_change"]
            assert expected["matched"] == first["frame"] // 4 - 1
            assert list(first["selected"]) == expected["first_change"]["current"]
            assert list(first["trial"]) == expected["first_change"]["trial"]
            assert all(pair["changes"][0][k] == value for k, value in expected["decisions"][0].items())
        else:
            assert expected["first_change"] is None and expected["matched"] == 1199
            assert pair["common_pictures"] == 1199
    assert boards["dec07"]["first_change"] is None
    walk = {}
    third = {}
    for name, role in (("selected", "parent"), ("trial", "trial")):
        rows = load_case("dec09", role, plan, index, cache, study=HERE)[0]
        walk[name] = first_floor(rows)
        third[name] = floor_three(rows, walk[name])
    assert walk["selected"]["moves"] == 20 and walk["selected"]["food"] == 2
    report["walk"] = walk
    report["floor_three"] = third
    report["coverage"]["changed_keys"] = sum(len(b["changes"]) for b in boards.values())
    report["coverage"]["stairs"] = sum(e["crossed"] for b in boards.values() for e in b["changes"])
    report["checks"]["dec09_gain"] = boards["dec09"]["delta"] > 0
    report["checks"]["shorter"] = walk["trial"]["moves"] < walk["selected"]["moves"]
    report["checks"]["kept_food"] = walk["trial"]["food"] >= walk["selected"]["food"]
    report["checks"]["acted"] = report["coverage"]["changed_keys"] > 0
    report["checks"].pop("fresh_win")
    report["eligible_for_fresh_games"] = all(report["checks"].values())
    del report["advance"]
    return report


if __name__ == "__main__":
    print(json.dumps(run_series(__file__, HERE, observe, results), indent=2))
