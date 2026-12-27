"""Measure the second return on the first full Ubuntu clock and reconstruct the changed move."""
from argparse import ArgumentParser
import json
from pathlib import Path

from check_repeat import FORK, HERE, PARENT, check_kit, load, monitor, read, replay_camera
from verify_station import crossing, landmark, move, position, restore_member, verified_game
from station_limit import stationary


def trial_game(cache):
    study = read(HERE / "study.json")
    package = read(HERE / study["trial_package"])
    candidate = read(HERE / study["pins"]["trial"])
    parent = read(HERE / study["pins"]["parent"])
    assert package["parent"] == parent["source"]
    assert all(package[k] == candidate[k] for k in ("source", "notebook"))
    index = read(HERE / "archives.json")
    sources = index["pairs"]["ubuntu-dec06"]
    archive = restore_member(sources["practice-records.tar.gz"], index, cache)
    date, roles = study["days"]["dec06"]
    assert roles == ["trial"] and study["seconds"] == 240
    rows, opening, card = verified_game(archive, "trial", date, study["seconds"], package)
    return rows, opening, card, sources["trial-decisions.zst"], index


def prefix(parent, trial):
    before, opening, old, _, _ = parent
    after, other, new, _, _ = trial
    assert old["seed"] == new["seed"] and opening == other
    pairs = list(zip(before, after, strict=True))
    assert all(a["frame"] == b["frame"] for a, b in pairs)
    change = next(i for i, (a, b) in enumerate(pairs) if move(a) != move(b))
    assert change == 1006 and before[change]["frame"] == FORK
    assert before[change]["key"] == "ArrowUp" and after[change]["key"] == "ArrowDown"
    for a, b in pairs[:change+1]:
        assert a["image_sha256"] == b["image_sha256"]
        assert a.get("maze_tiles") == b.get("maze_tiles") and a.get("hud") == b.get("hud")
    return dict(matched_replies=change, matched_pictures=change+1, opening_matches=True,
                first_change=landmark(before[change]), parent="ArrowUp", trial="ArrowDown")


def attempt(rows):
    path = crossing(rows)
    for floor in path["floors"]:
        if floor["floor"] >= 24:
            board = rows[floor["frame"] // 4 - 1]["maze_tiles"]
            estimate = stationary(board, floor["battery"])
            floor["nearest_battery"] = estimate["nearest_battery"]
            floor["shortest_exit"] = estimate["shortest_exit"]
    return path


def turns_around_return(rows):
    """Check the cost independently by enumerating each set of reachable batteries."""
    pictures = []
    for frame in range(FORK - 16, FORK + 17, 8):
        row = rows[frame // 4 - 1]
        assert row["frame"] == frame and row["hud"]["floor"] == 23
        bounds = stationary(row["maze_tiles"], row["hud"]["battery"])
        pictures.append(dict(**landmark(row), key=row["key"], steps_to_exit=bounds["shortest_exit"],
                             exit_charge_bound=bounds["upper_bound"]))
    assert [p["position"] for p in pictures[:3]] == [289, 259, 289]
    assert [p["battery"] for p in pictures[:3]] == [15, 14, 13]
    return pictures


def replay(game, cache, installed, kit, *, original):
    rows, _, card, camera, index = game
    pin = read(HERE / "package.json")
    result = replay_camera(installed, kit, cache, camera, index, rows, pin, monitor=monitor)
    if original:
        assert result["matched"] == 1006 and result["first_change"]["frame"] == FORK
        assert result["first_change"]["trial"][1]["key"] == "ArrowDown"
    else:
        assert result["first_change"] is None and result["matched"] == card["replies"]
    assert result["decisions"][0]["frame"] == FORK
    for event in result["decisions"]:
        row = rows[event["frame"] // 4 - 1]
        assert event["jpeg"] == row["image_sha256"] and event["position"] == position(row)
        assert event["charge"] == row["hud"]["battery"] and event["repeated"] < 4 <= event["reserve"]
        assert row["key"] == event["proposed" if original else "chosen"]
    return result


def compare(cache, installed, kit):
    check_kit(kit)
    parent = load("ubuntu", cache)
    # Each release has an independently pinned file named ubuntu-dec06-practice-records.tar.gz.
    child = cache / "second-return"
    child.mkdir(exist_ok=True)
    trial = trial_game(child)
    games = {"selected": load("selected", cache), "detour": parent, "trial": trial}
    paired = prefix(parent, trial)
    records = {}
    for role, (rows, _, card, _, _) in games.items():
        assert card["replies"] == 1199 and card["receipts"] == 1198
        assert card["seed"] == parent[2]["seed"]
        records[role] = dict(card=card, crossing=attempt(rows))
    for name in ("detour", "trial"):
        records[name]["return"] = turns_around_return(games[name][0])
    original = records["detour"]["return"]
    assert [(p["steps_to_exit"], p["exit_charge_bound"]) for p in original[2:4]] == [(8, 5), (9, 3)]
    previous = read(PARENT / "results.json")["games"]
    assert previous["ubuntu"]["card"] == parent[2] and previous["selected"]["card"] == games["selected"][2]
    assert previous["ubuntu"]["replay"]["matched"] == 1199
    earlier = read(HERE / "original.json")
    assert earlier["parent"] == parent[2]["notebook"] and earlier["trial"] == trial[2]["notebook"]
    controls = earlier["controls"]
    assert set(controls) == {"dec03", "dec04", "dec05"}
    assert all(c["matched"] == 1199 and c["first_change"] is None for c in controls.values())
    records["detour"]["with_new_player"] = replay(parent, cache, installed, kit, original=True)
    records["trial"]["replay"] = replay(trial, child, installed, kit, original=False)
    assert records["detour"]["with_new_player"]["decisions"] == records["trial"]["replay"]["decisions"][:1]
    peaks = {role: data["card"]["peak"]["score"] for role, data in records.items()}
    assert peaks["selected"] == peaks["detour"] == 1032
    floors = records["trial"]["crossing"]["floors"]
    passed = peaks["trial"] > 1032 and floors[-1]["floor"] >= 25
    return dict(comparison=paired, controls=sum(c["matched"] for c in controls.values()),
                games=records, scores=peaks, fresh_boards=passed)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("cache", "installed", "kit"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    args.cache.mkdir(parents=True, exist_ok=True)
    print(json.dumps(compare(**vars(args)), indent=2))
