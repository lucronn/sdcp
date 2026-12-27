"""Compare the two released players and verify each new choice on its original camera."""
from contextlib import contextmanager
from copy import deepcopy
import json
from unittest.mock import patch

from check_repeat import HERE, PARENT, monitor as watch_return, read
from check_original import monitor as watch_station
from fresh import compare_pair, measure_boards, run_series
from station_limit import stationary
from verify_departure import OFFSETS, paid_state, position, witnessed


def reply(action):
    return action.tool, action.params


@contextmanager
def monitor(agent, events):
    """Disable one suggestion on an independent copy of exactly the same pre-move state."""
    step = agent.DungeonNavigator.step

    def observe(player, obs, *, require_match=False):
        # Native JPEG filter handles belong to the live decoder. Copy only the decision history.
        readings = agent.DungeonReadings()
        readings.terrain = deepcopy(player.readings.terrain)
        previous = deepcopy(player, {id(player.readings): readings})
        stations, returns = [], []
        with watch_station(agent, stations), watch_return(agent, returns):
            actual = step(player, obs, require_match=require_match)
        if not (stations or returns):
            return actual
        event, = stations + returns
        owner, name = (agent, "station_approach") if stations else (agent.DungeonReversals, "protect_exit")
        # Reuse the exact decoded picture. Terrain reconciliation still runs on the prior history.
        assert player.last_image == obs.image
        previous.last_image = obs.image
        previous.last_scene = deepcopy(player.last_scene)
        readings.terrain_view = player.readings.terrain_view
        control = step(deepcopy(previous), obs, require_match=require_match)
        assert reply(control) == reply(actual)
        with patch.object(owner, name, new=lambda *args: None):
            other = step(previous, obs, require_match=require_match)
        events.append(dict(event, rule=name, sent=reply(actual), without_rule=reply(other),
                           changed=reply(other) != reply(actual),
                           corridor_suppressed=previous.corridor is not None and player.corridor is None))
        return actual

    with patch.object(agent.DungeonNavigator, "step", observe):
        yield


def paid_step(rows, i):
    """One ordinary step with a clean receipt and a pictured cost of one charge."""
    if i < 0 or i + 2 >= len(rows):
        return False
    start, wait, after = rows[i:i+3]
    pos, floor, food, charge = paid_state(start)
    if pos < 0 or not charge or start["key"] not in OFFSETS:
        return False
    dest = pos + OFFSETS[start["key"]]
    return (0 <= dest < 600 and start["maze_tiles"][dest] == "."
            and paid_state(start) == paid_state(wait)
            and paid_state(after) == (dest, floor, food, charge - 1)
            and witnessed(start, wait) and witnessed(wait, after))


def just_returned(rows, i):
    return (i >= 4 and paid_step(rows, i-4) and paid_step(rows, i-2)
            and position(rows[i-4]) == position(rows[i]))


def inspect_event(rows, event):
    index = event["frame"] // 4 - 1
    row = rows[index]
    assert row["image_sha256"] == event["jpeg"] and row["frame"] == event["frame"]
    assert (row["tool"], row["params"]) == tuple(event["sent"])
    assert position(row) == event["position"] and row["hud"]["battery"] == event["charge"]
    assert event["changed"] == (event["sent"] != event["without_rule"])
    if event["rule"] == "protect_exit":
        assert just_returned(rows, index) and position(rows[index-2]) == event["previous"]
        assert event["position"] + OFFSETS[event["proposed"]] == event["previous"]
        assert event["repeated"] < 4 <= event["reserve"]
    verified = row["key"] == event["chosen"] and paid_step(rows, index)
    landing = rows[index+2] if verified else None
    return dict(event, floor=row["hud"]["floor"], confirmed=verified,
                destination=position(landing) if verified else None,
                landing_jpeg=landing["image_sha256"] if verified else None)


def longest_walk(rows, returns):
    """Measure contiguous paid steps between the same two squares without double counting."""
    runs = []
    for event in returns:
        if not event["paid_again"]:
            continue
        issued = event["frame"]
        if not runs or runs[-1][1] != issued:
            runs.append([issued - 16, issued + 8])
        else:
            runs[-1][1] = issued + 8
    if not runs:
        return None
    start, end = max(runs, key=lambda span: span[1] - span[0])
    landings = [rows[f // 4 - 1] for f in range(start, end + 1, 8)]
    first, last = landings[0], landings[-1]
    positions = [position(r) for r in landings]
    assert len(set(positions)) == 2 and positions[:-2] == positions[2:]
    assert len({(r["hud"]["floor"], r["hud"]["nutrients"]) for r in landings}) == 1
    cost = first["hud"]["battery"] - last["hud"]["battery"]
    assert cost == len(landings) - 1
    return dict(entered=start, left=end, seconds=(end - start) / 20, moves=cost,
                tiles=positions[:2], floor=first["hud"]["floor"], nutrients=first["hud"]["nutrients"],
                before=first["hud"]["battery"], after=last["hud"]["battery"],
                first_picture=first["image_sha256"], final_picture=last["image_sha256"])


def first_attempt(rows):
    end = next((i for i, r in enumerate(rows) if r["key"] == "r"), len(rows))
    visible = [r for r in rows[:end] if r.get("hud") and position(r) >= 0]
    final_floor = visible[-1]["hud"]["floor"]
    entry = next(r for r in visible if r["hud"]["floor"] == final_floor)
    limits = stationary(entry["maze_tiles"], entry["hud"]["battery"])
    returns = []
    for i, row in enumerate(rows[:end]):
        if row["key"] not in OFFSETS or not just_returned(rows, i):
            continue
        player = position(row)
        prior = position(rows[i-2])
        repeats = player + OFFSETS[row["key"]] == prior
        paid_again = repeats and paid_step(rows, i)
        margin = None
        if paid_again:
            # Charge left by a shortest walk if every step costs one, with no pickup credit.
            landing = rows[i+2]
            charge = landing["hud"]["battery"]
            margin = charge - stationary(landing["maze_tiles"], charge)["shortest_exit"]
        returns.append(dict(frame=row["frame"], floor=row["hud"]["floor"], charge=row["hud"]["battery"],
                            repeats=repeats, paid_again=paid_again, direct_margin_after=margin))
    empty = next((r for r in rows[:end+1] if (r.get("hud") or {}).get("battery") == 0), None)
    return dict(floor=final_floor, entered=entry["frame"], entry_charge=entry["hud"]["battery"],
                entry_jpeg=entry["image_sha256"], nearest_battery=limits["nearest_battery"],
                shortest_exit=limits["shortest_exit"], depleted=empty["frame"] if empty else None,
                last_visible_frame=visible[-1]["frame"], returns=returns,
                longest_walk=longest_walk(rows, returns))


def compare(selected, trial, events):
    pair = compare_pair(selected, trial, events)
    left, right = selected[0], trial[0]
    first = pair["first_change"]
    common = first["frame"] // 4 if first else len(left)
    assert all(a.get("hud") == b.get("hud") and a.get("maze_tiles") == b.get("maze_tiles")
               for a, b in zip(left[:common], right[:common], strict=True))
    choices = [inspect_event(right, e) for e in events]
    changed = [e for e in choices if e["changed"]]
    if first:
        attributed = bool(changed and changed[0]["frame"] == first["frame"]
                          and tuple(changed[0]["without_rule"]) == first["selected"]
                          and tuple(changed[0]["sent"]) == first["trial"])
    else:
        attributed = not changed
    return dict(pair, suggestions=choices, changes=len(changed), attributed=attributed,
                verified=sum(e["confirmed"] for e in changed),
                first_attempt=dict(selected=first_attempt(left), trial=first_attempt(right)))


def results(cache, plan, index, replays):
    assert list(plan["days"]) == ["dec07", "dec08", "dec09", "dec10"]
    assert read(HERE / "package.json")["parent"] == read(PARENT / "package.json")["source"]
    assert read(PARENT / "package.json")["parent"] == read(HERE / plan["parent_package"])["source"]
    labels = {f"ubuntu-{case}-{role}" for case, (_, roles) in plan["days"].items() for role in roles}
    assert set(index["installations"]) == set(index["pairs"]) == labels
    for case, (_, roles) in plan["days"].items():
        for role in roles:
            stage = index["installations"][f"ubuntu-{case}-{role}"]
            assert stage["tests"] == read(HERE / plan[role + "_package"])["installed_tests"]
            assert stage["kit_files"] == 102 and stage["attempt"] == 1
            assert index["jobs"][f"play ({case}, {role})"] == "success"
    report = measure_boards(cache, plan, index, replays, HERE, compare)
    boards = report["boards"].values()
    coverage = report["coverage"]
    coverage["changes"] = sum(b["changes"] for b in boards)
    coverage["verified"] = sum(b["verified"] for b in boards)
    report["checks"]["attributed"] = all(b["attributed"] for b in boards)
    report["checks"]["confirmed"] = coverage["verified"] == coverage["changes"] > 0
    report["advance"] = all(report["checks"].values())
    return report


if __name__ == "__main__":
    print(json.dumps(run_series(__file__, HERE, monitor, results), indent=2))
