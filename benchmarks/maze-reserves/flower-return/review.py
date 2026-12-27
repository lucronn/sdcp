"""Verify the November 26 junction, both first game clocks and the earlier controls."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DETOUR = HERE.parent / "flower-detour"
CONTROLS = HERE.parent / "nearby-exit"
sys.path.insert(0, str(DETOUR))
from compare import load_game, move, nutrients_by_floor, read


def snapshot(row):
    tiles = row["maze_tiles"]
    return dict(frame=row["frame"], seconds=row["seconds"], jpeg=row["image_sha256"],
                position=tiles.index("@"), key=row["key"], flowers=tiles.count("f"), **row["hud"])


def entrance(rows, floor):
    return next((snapshot(row) for row in rows if (row.get("hud") or {}).get("floor") == floor), None)


def junction(before, after):
    pairs = list(zip(before, after, strict=True))
    same = next((i for i, (a, b) in enumerate(pairs) if a["image_sha256"] != b["image_sha256"]), len(pairs))
    index = next(i for i, (a, b) in enumerate(pairs) if move(a) != move(b))
    expected = read(HERE / "prefix.json")
    a, b = pairs[index]
    fork = expected["first_change"]
    assert index == expected["matched_prefix"] == 475 and same > index
    assert a["frame"] == b["frame"] == fork["frame"] == 1904
    assert a["image_sha256"] == fork["sha256"] and a["maze_tiles"] == b["maze_tiles"]
    assert a["hud"] == b["hud"] == fork["hud"]
    assert list(move(a)) == fork["recorded"] and list(move(b)) == fork["proposed"]
    assert a["key"] == "ArrowUp" and b["key"] == "ArrowRight"
    trip = [snapshot(after[i]) for i in range(index - 4, index + 1, 2)]
    assert [s["position"] for s in trip] == [368, 338, 368]
    assert [s["battery"] for s in trip] == [29, 28, 27]
    assert all(s["nutrients"] == 15 and s["floor"] == 12 for s in trip)
    assert b["maze_tiles"][368:371] == "@.f"
    old, new = (snapshot(rows[index + 2]) for rows in (before, after))
    landed = (old["position"] == 338 and new["position"] == 369 and
              new["battery"] == old["battery"] == 26 and new["floor"] == old["floor"] == 12)
    waiting = after[index + 2]
    contact = after[index + 4]
    waited_at_wall = (new["key"] == "ArrowDown" and waiting["maze_tiles"][399] == "#"
                      and contact["maze_tiles"].index("@") == 369
                      and contact["hud"]["battery"] == new["battery"] - 1
                      and contact["key"] == "ArrowRight" and contact["maze_tiles"][370] == "f")

    # Contact may register on the counter before the flower vanishes.
    gain = None
    cleared = None
    for row in after[index + 1:]:
        hud = row.get("hud")
        if not hud:
            continue
        if hud["floor"] != 12:
            break
        if hud["nutrients"] > trip[-1]["nutrients"]:
            if gain is None:
                gain = snapshot(row)
            if row["maze_tiles"].count("f") < trip[-1]["flowers"]:
                cleared = snapshot(row)
                break
    return dict(matched_moves=index, matched_pictures=same, trip=trip, original_key=a["key"],
                original_landing=old, trial_landing=new, landed=landed, waited_at_wall=waited_at_wall,
                contact=snapshot(contact), counter=gain, cleared=cleared)


def compare(controls, previous, mac, ubuntu):
    games = {
        "selected": load_game(CONTROLS, "ubuntu", controls, "parent"),
        "short_exit": load_game(CONTROLS, "ubuntu", controls),
        "battery": load_game(DETOUR, "ubuntu", previous),
        "junction": load_game(HERE, "ubuntu", ubuntu),
        "mac": load_game(HERE, "mac", mac),
    }
    opening = games["selected"][1]
    assert all(op == opening for role, (_, op, _) in games.items() if role != "mac")
    assert all(games["mac"][1][k] == value for k, value in opening.items() if k != "images")
    cards = {}
    for role, (rows, _, card) in games.items():
        cards[role] = dict(card, floor_13=entrance(rows, 13), floor_30=entrance(rows, 30))
    assert len({c["seed"] for c in cards.values()}) == 1
    scores = {key: card["peak"]["score"] for key, card in cards.items()}
    assert [scores[k] for k in ("selected", "short_exit", "battery")] == [1333, 1302, 1271]
    earlier, fresh = games["battery"][0], games["junction"][0]
    event = junction(earlier, fresh)
    pairs = list(zip(fresh, games["mac"][0], strict=True))
    agreement = dict(frames=sum(a["frame"] == b["frame"] for a, b in pairs),
                     moves=sum(move(a) == move(b) for a, b in pairs),
                     boards=sum(a.get("maze_tiles") == b.get("maze_tiles") for a, b in pairs),
                     counters=sum(a.get("hud") == b.get("hud") for a, b in pairs))
    arrival = cards["junction"]["floor_13"]
    checks = dict(hosts=all(n == len(pairs) for n in agreement.values()),
                  landed=event["landed"], pickup=bool(event["counter"] and event["cleared"]),
                  nutrients=bool(arrival and arrival["nutrients"] >= 16),
                  beat_trials=scores["junction"] > max(scores["short_exit"], scores["battery"]),
                  at_least_selected=scores["junction"] >= scores["selected"])
    agreement["jpegs"] = sum(a["image_sha256"] == b["image_sha256"] for a, b in pairs)
    return dict(games=cards, scores=scores, junction=event, agreement=agreement,
                nutrient_changes=nutrients_by_floor(earlier, fresh, trial_label="junction"), checks=checks,
                expand=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("controls", "previous", "mac", "ubuntu"):
        cli.add_argument(name, type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
