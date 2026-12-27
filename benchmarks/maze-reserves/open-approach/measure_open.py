"""Verify the first Ubuntu game after declining an open approach to a flower."""
from argparse import ArgumentParser
import json
from pathlib import Path

from check_open import FORK, HERE, PARENT, check_kit, crossing, earlier, landmark, monitor, read, replay_camera
from check_return_series import paid_step, witnessed
from verify_station import move, restore_member, verified_game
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


def compare_prefix(parent, trial):
    before, opening, old, _, _ = parent
    after, other, new, _, _ = trial
    assert old["seed"] == new["seed"] and opening == other
    for card in (old, new):
        assert card["replies"] == 1199 and card["receipts"] == 1198
    pairs = list(zip(before, after, strict=True))
    assert all(a["frame"] == b["frame"] for a, b in pairs)
    change = next(i for i, (a, b) in enumerate(pairs) if move(a) != move(b))
    assert change == 1002 and before[change]["frame"] == FORK
    assert before[change]["key"] == "ArrowUp" and after[change]["key"] == "ArrowDown"
    for a, b in pairs[:change+1]:
        assert a["image_sha256"] == b["image_sha256"]
        assert a.get("maze_tiles") == b.get("maze_tiles") and a.get("hud") == b.get("hud")
    assert paid_step(before, change) and paid_step(after, change)
    return dict(matched_replies=change, matched_pictures=change+1, first_change=landmark(before[change]),
                parent_landing=landmark(before[change+2]), trial_landing=landmark(after[change+2]))


def attempt(rows):
    path = crossing(rows)
    for item in path["floors"]:
        if item["floor"] >= 24:
            index = item["frame"] // 4 - 1
            current = rows[index]
            board = current["maze_tiles"]
            if board is None:
                # The last step can reach the stairs with no charge left to reveal the room.
                # crossing() already checked the staircase, the paid move and the floor increment.
                assert item == path["depleted"] and item["battery"] == 0 and item["position"] == -1
                assert item["score"] == item["floor"] * item["nutrients"]
                following = rows[index + 1]
                assert current["key"] == "r" and witnessed(current, following)
                assert current["hud"] == following["hud"]
                item["confirmed_hud"] = landmark(following)
                item["nearest_battery"] = item["shortest_exit"] = None
                continue
            bounds = stationary(board, item["battery"])
            item["nearest_battery"] = bounds["nearest_battery"]
            item["shortest_exit"] = bounds["shortest_exit"]
    return path


def compare(cache, installed, kit):
    check_kit(kit)
    parent = earlier(cache)
    trial = trial_game(cache)
    prefix = compare_prefix(parent, trial)
    previous = read(PARENT / "results.json")["games"]["trial"]
    assert previous["card"] == parent[2] and previous["replay"]["matched"] == 1199
    assert previous["crossing"] == attempt(parent[0])
    original = read(HERE / "original.json")
    assert parent[2]["notebook"] == original["parent"] and trial[2]["notebook"] == original["trial"]
    assert set(original["controls"]) == {"dec03", "dec04", "dec05"}
    assert all(item["matched"] == 1199 and item["first_change"] is None
               for item in original["controls"].values())
    rows, _, card, name, index = trial
    player = read(HERE / "package.json")
    replay = replay_camera(installed, kit, cache, name, index, rows, player, monitor=monitor)
    assert replay["matched"] == card["replies"] and replay["first_change"] is None
    assert replay["decisions"][:1] == original["original"]["decisions"]
    for turn in replay["decisions"]:
        i = turn["frame"] // 4 - 1
        row = rows[i]
        assert row["image_sha256"] == turn["jpeg"] and row["key"] == turn["chosen"]
        assert row["hud"]["battery"] == turn["charge"] and paid_step(rows, i)
        assert turn["options"][turn["chosen"]]["destination"] == landmark(rows[i+2])["position"]
    path = attempt(rows)
    assert parent[2]["peak"]["score"] == 1075
    checks = dict(improved=card["peak"]["score"] > 1075, floor=path["floors"][-1]["floor"] >= 25)
    return dict(comparison=prefix, parent=previous, trial=dict(card=card, crossing=path, replay=replay),
                controls=3597, checks=checks, fresh_boards=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("cache", "installed", "kit"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(compare(**vars(args)), indent=2))
