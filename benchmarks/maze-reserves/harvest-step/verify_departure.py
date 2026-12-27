"""Check the harvest, following paid move and full four-minute practice clocks."""
from argparse import ArgumentParser
import json
from pathlib import Path
from trace_departure import HERE, load, read
from compare import move, clean_receipt

OFFSETS = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}


def position(row):
    return (row.get("maze_tiles") or "").find("@")


def paid_state(row):
    hud = row.get("hud") or {}
    return position(row), hud.get("floor"), hud.get("nutrients"), hud.get("battery")


def witnessed(before, after):
    ack = after["previous"]
    return clean_receipt(after, before) and ack["run_frame"] <= ack["received_frame"] <= after["frame"]


def verify_walk(event, rows):
    i = event["frame"] // 4 - 1
    first, sent, credit, landing = rows[i-1:i+3]
    assert event["frame"] == sent["frame"] and event["jpeg"] == sent["image_sha256"]
    assert sent["key"] == event["key"] and first["key"] in OFFSETS
    player, floor, food, charge = paid_state(first)
    assert (player, floor, food, charge) == tuple(event[k] for k in ("player", "floor", "food", "charge"))
    assert paid_state(first) == paid_state(sent)
    flower = player + OFFSETS[first["key"]]
    dest = player + OFFSETS[sent["key"]]
    board = first["maze_tiles"]
    assert board == sent["maze_tiles"] and board[flower] == "f"
    assert (flower, dest) == (event["flower"], event["end"]) and (board[dest] == "." or dest == flower)
    assert witnessed(first, sent) and witnessed(sent, credit) and witnessed(credit, landing)
    fuel = min(charge + 10, 49)
    credited = (credit["frame"] == event.get("credit_frame") and credit["tool"] == "skip"
                and paid_state(credit) == (player, floor, food + 1, fuel))
    arrived = (landing["frame"] == event.get("landing_frame")
               and paid_state(landing) == (dest, floor, food + 1, fuel - 1)
               and landing["maze_tiles"][flower] != "f")
    return dict(issued=sent["frame"], seconds=sent["seconds"], player=player, flower=flower,
                destination=dest, key=sent["key"], charge_before=charge, food_before=food,
                credit_frame=credit["frame"], marker_visible=(credit.get("maze_tiles") or "")[flower:flower+1] == "f",
                landing_frame=landing["frame"], landing_jpeg=landing["image_sha256"], observed=paid_state(landing),
                confirmed=credited and arrived)


def summary(rows):
    floors = {}
    hits = []
    for i, row in enumerate(rows):
        hud = row.get("hud")
        if hud:
            floors.setdefault(hud["floor"], row["frame"])
        if not hud or row["key"] not in OFFSETS or position(row) < 0 or i + 2 >= len(rows):
            continue
        target = position(row) + OFFSETS[row["key"]]
        if row["maze_tiles"][target] != "f":
            continue
        # Count the counter transition only once. An early departure can press
        # the same direction while the spent flower still appears under it.
        wait, credit = rows[i+1:i+3]
        expected = (position(row), hud["floor"], hud["nutrients"] + 1, min(49, hud["battery"] + 10))
        if paid_state(wait) == paid_state(row) and paid_state(credit) == expected:
            hits.append(wait["tool"])
    return dict(first_floor_frames=floors, catches=len(hits), waited=hits.count("skip"))


def compare_progress(parent, rows, departures):
    """How long did the two players visit the same positions with the same visible counters?"""
    def payments(game):
        changes = []
        for row in game:
            if not row.get("hud") or position(row) < 0:
                continue
            if not changes or paid_state(row) != paid_state(changes[-1]):
                changes.append(row)
        return changes

    def commands(game):
        return [r for r in game if r["tool"] == "press_key"]

    def prefix(first, second, key):
        return next((i for i, (a, b) in enumerate(zip(first, second)) if key(a) != key(b)),
                    min(len(first), len(second)))

    early, later = payments(parent), payments(rows)
    a_keys, b_keys = commands(parent), commands(rows)
    count = prefix(early, later, paid_state)
    matching = prefix(a_keys, b_keys, move)
    # Compare the same requested key by ordinal. A shorter wait changes its
    # lead over the previous one. Keep any shift outside the harvest rule.
    issued = {step["issued"] for step in departures}
    previous_lead = 0
    saved = 0
    other_shifts = []
    for a, b in zip(a_keys[:matching], b_keys[:matching]):
        lead = a["frame"] - b["frame"]
        change = lead - previous_lead
        if b["frame"] in issued and change == 4:
            saved += 1
        elif change or b["frame"] in issued:
            other_shifts.append(dict(original=a["frame"], trial=b["frame"], key=b["key"],
                                     shift_frames=change, early_step=b["frame"] in issued))
        previous_lead = lead
    exact = sum(a.get("maze_tiles") == b.get("maze_tiles") for a, b in zip(early[:count], later[:count]))
    last = None
    if count:
        a, b = early[count-1], later[count-1]
        last = dict(state=paid_state(a), original=a["frame"], trial=b["frame"],
                    seconds_ahead=(a["frame"] - b["frame"]) / 20)
    return dict(controls=dict(original=len(a_keys), trial=len(b_keys), common_prefix=matching),
                timing=dict(one_tick_departures=saved, other_shifts=other_shifts,
                            seconds_ahead_on_last_matching_key=previous_lead / 20),
                positions_and_counters=dict(original=len(early), trial=len(later), common_prefix=count,
                                            equal_boards_within_prefix=exact, last=last))


def comparison(rows, trace, card, parent, host):
    assert trace["matched"] == card["replies"] == len(rows) == 1199 and card["receipts"] == 1198
    assert trace["notebook"] == card["notebook"] and trace["host"] == host
    pairs = list(zip(parent, rows, strict=True))
    fork = next((i for i, (a, b) in enumerate(pairs) if move(a) != move(b)), None)
    shared = next((i for i, (a, b) in enumerate(pairs) if a["image_sha256"] != b["image_sha256"]), len(rows))
    steps = [verify_walk(event, rows) for event in trace["decisions"]]
    expected = (291, 1, 3, 48)
    opening = (fork == 23 and rows[fork]["key"] == "ArrowDown" and (host == "mac" or shared > fork)
               and paid_state(rows[24]) == (261, 1, 3, 49) and paid_state(rows[25]) == expected
               and rows[25]["frame"] == 104 and bool(steps) and steps[0]["issued"] == 96)
    before, after = summary(parent), summary(rows)
    leads = {floor: (frame - after["first_floor_frames"][floor]) / 20
             for floor, frame in before["first_floor_frames"].items() if floor in after["first_floor_frames"]}
    return dict(first_difference=rows[fork]["frame"] if fork is not None else None, matching_jpegs=shared,
                first_step_early=opening, departures=steps, confirmed=sum(item["confirmed"] for item in steps),
                summary=after, seconds_ahead_at_entry=leads, progress=compare_progress(parent, rows, steps), result=card)


def score(selected, mac, ubuntu):
    parent, layout, reference, _, _ = load("selected", selected)
    assert reference["peak"]["score"] == 1612 and reference["replies"] == 1199 and reference["receipts"] == 1198
    assert parent[23]["tool"] == "skip" and parent[24]["key"] == "ArrowDown"
    assert paid_state(parent[24]) == (261, 1, 3, 49) and paid_state(parent[26]) == (291, 1, 3, 48)
    assert parent[26]["frame"] == 108 and paid_state(parent[25]) != paid_state(parent[26])
    results, games = {}, {}
    for host, cache in (("mac", mac), ("ubuntu", ubuntu)):
        rows, opening, card, index, camera = load(host, cache)
        assert card["seed"] == reference["seed"]
        if host == "ubuntu":
            assert opening == layout
        else:
            # These two fields contain host-specific JPEG digests.
            image_fields = {"images", "prefix_through_opening"}
            assert opening.keys() == layout.keys()
            assert all(opening[k] == layout[k] for k in opening.keys() - image_fields)
        trace = read(HERE / (host + "-trace.json"))
        assert trace["camera_sha256"] == index["files"][camera]["sha256"]
        results[host] = comparison(rows, trace, card, parent, host)
        games[host] = rows
    both = list(zip(games["mac"], games["ubuntu"], strict=True))
    equal = dict(controls=sum(move(a) == move(b) for a, b in both),
                 counters=sum(a.get("hud") == b.get("hud") for a, b in both),
                 board=sum(a.get("maze_tiles") == b.get("maze_tiles") for a, b in both))
    checks = dict(first_landing=all(r["first_step_early"] for r in results.values()),
                  all_steps=all(r["confirmed"] == len(r["departures"]) > 0 for r in results.values()),
                  no_score_loss=all(r["result"]["peak"]["score"] >= reference["peak"]["score"]
                                    for r in results.values()))
    return dict(selected=dict(result=reference, summary=summary(parent)), trials=results,
                host_matches=equal, checks=checks, widen=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("selected", "mac", "ubuntu"):
        cli.add_argument(name, type=Path)
    if not __debug__:
        cli.error("Run with checks enabled")
    print(json.dumps(score(**vars(cli.parse_args())), indent=2))
