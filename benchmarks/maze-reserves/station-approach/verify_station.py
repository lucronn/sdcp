"""Check charge and pictured outcomes from the first changed key through the first attempt."""
from argparse import ArgumentParser
import json
from pathlib import Path

from check_original import HERE, SELECTED, check_kit, monitor, read, replay_camera, selected
from compare import move, restore_member, verified_game
from verify_departure import OFFSETS, paid_state, position, witnessed

FORK = 3724


def load(host, cache):
    if host == "selected":
        (rows, opening, card, _, name), index = selected("dec06", cache)
        return rows, opening, card, name, index
    index = read(HERE / "archives.json")
    plan = read(HERE / "study.json")
    sources = index["pairs"][host + "-dec06"]
    archive = restore_member(sources["practice-records.tar.gz"], index, cache)
    role = "parent" if host == "control" else "trial"
    day = plan["days"]["dec06"][0]
    package = read(HERE / plan[role + "_package"])
    release = read(HERE / plan["pins"][role])
    assert all(package[k] == release[k] for k in ("notebook", "source"))
    rows, opening, card = verified_game(archive, role, day, plan["seconds"], package)
    return rows, opening, card, sources[role + "-decisions.zst"], index


def landmark(row):
    return dict(frame=row["frame"], seconds=row["seconds"], jpeg=row["image_sha256"],
                position=position(row), **row["hud"])


def crossing(rows):
    """Reconcile each charge change against its command, receipt and the preceding picture."""
    opening = FORK // 4 - 1
    first = rows[opening]
    assert first["frame"] == FORK and paid_state(first) == (285, 22, 41, 19)
    floors = [landmark(first)]
    pickups = []
    changes = 0
    end = None
    for i in range(opening + 2, len(rows)):
        order, before, after = rows[i-2:i+1]
        if not after.get("hud"):
            continue
        if after["hud"] == before["hud"]:
            continue
        assert order["key"] in OFFSETS and witnessed(order, before) and witnessed(before, after)
        start, level, food, charge = paid_state(before)
        pos, next_level, next_food, remaining = paid_state(after)
        target = start + OFFSETS[order["key"]]
        changes += 1
        delta = remaining - charge
        if next_level == level + 1:
            assert before["maze_tiles"][target] == ">" and delta == -1 and food == next_food
            floors.append(landmark(after))
        elif next_food == food + 1:
            assert before["maze_tiles"][target] == "f" and next_level == level and start == pos
            assert remaining == min(49, charge + 10)
            pickups.append(dict(kind="flower", at=target, issued=order["frame"],
                                prior_charge=charge, **landmark(after)))
        elif delta > 0:
            assert before["maze_tiles"][target] == "b" and next_level == level and pos == target
            assert remaining == min(49, charge + 5) and food == next_food
            pickups.append(dict(kind="battery", at=target, issued=order["frame"],
                                prior_charge=charge, **landmark(after)))
        else:
            assert delta == -1 and next_level == level and food == next_food
            if remaining:
                assert pos == (start if before["maze_tiles"][target] == "#" else target)
        if remaining == 0:
            end = landmark(after)
            break
    return dict(floors=floors, pickups=pickups, paid_turns=changes, depleted=end)


def paired(left, right):
    rows, opening, old, _, _ = left
    trial, other, new, _, _ = right
    assert old["seed"] == new["seed"]
    assert old["notebook"] == read(SELECTED / "selection.json")["notebook"]
    assert new["notebook"] == read(HERE / "candidate.json")["notebook"]
    for card in (old, new):
        assert card["replies"] == 1199 and card["receipts"] == 1198
    pairs = list(zip(rows, trial, strict=True))
    assert all(a["frame"] == b["frame"] for a, b in pairs)
    i = next(n for n, (a, b) in enumerate(pairs) if move(a) != move(b))
    before, after = pairs[i]
    common = pairs[:i+1]
    assert i == 930 and before["frame"] == FORK
    assert before["key"] == "ArrowLeft" and after["key"] == "ArrowUp"
    assert all(a.get("maze_tiles") == b.get("maze_tiles") and a.get("hud") == b.get("hud")
               for a, b in common)
    exact = sum(a["image_sha256"] == b["image_sha256"] for a, b in common)
    assert opening["walls"] == other["walls"]
    return dict(opening_matches=opening == other, same_opening_walls=True,
                matched_commands=i, matched_boards_and_counters=len(common), matching_jpegs=exact,
                first_change=FORK, selected=before["key"], trial=after["key"],
                identical_prefix=opening == other and exact == len(common))


def replay(host, cache, installed, kit):
    rows, _, card, name, index = load(host, cache)
    check_kit(kit)
    pin = read(HERE / "package.json")
    result = replay_camera(installed, kit, cache, name, index, rows, pin, monitor=monitor)
    assert result["first_change"] is None and result["matched"] == card["replies"]
    for item in result["decisions"]:
        row = rows[item["frame"] // 4 - 1]
        assert row["key"] == item["chosen"] and item["jpeg"] == row["image_sha256"]
        assert row["hud"]["battery"] == item["charge"] and position(row) == item["position"]
    assert result["decisions"][0]["frame"] == FORK and result["decisions"][0]["ordinary"] == "ArrowLeft"
    return result


def verify(cache, installed, kit):
    archive = {host: load(host, cache) for host in ("selected", "control", "ubuntu", "mac")}
    games = {host: dict(card=data[2], crossing=crossing(data[0])) for host, data in archive.items()}
    ubuntu = paired(archive["selected"], archive["ubuntu"])
    mac = paired(archive["control"], archive["mac"])
    cross = paired(archive["selected"], archive["mac"])
    for host in ("ubuntu", "mac"):
        games[host]["replay"] = replay(host, cache, installed, kit)
    for name in ("selected", "control"):
        game = games[name]
        assert game["card"]["peak"]["score"] == 1032
        assert game["crossing"]["floors"][-1]["floor"] == 24
    earlier = read(HERE / "original.json")
    assert earlier["trial"] == read(HERE / "package.json")["notebook"]
    assert earlier["selected"] == read(SELECTED / "package.json")["notebook"]
    controls = [earlier["boards"][case] for case in ("dec03", "dec04", "dec05")]
    checks = dict(controls=all(c["matched"] == 1199 and c["first_change"] is None for c in controls),
                  same_host_images=ubuntu["identical_prefix"] and mac["identical_prefix"],
                  original_cross_host_images=cross["identical_prefix"])
    for host in ("mac", "ubuntu"):
        game = games[host]
        checks[host + "_score"] = game["card"]["peak"]["score"] > 1032
        checks[host + "_survival"] = game["crossing"]["floors"][-1]["floor"] > 24
    # The Mac control was registered after observing the opening JPEG difference.
    same_host = all(ok for name, ok in checks.items() if name != "original_cross_host_images")
    return dict(games=games, ubuntu=ubuntu, mac=mac, cross_host=cross, checks=checks,
                same_host_passed=same_host, advance=all(checks.values()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("cache", "installed", "kit"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with verification enabled")
    args.cache.mkdir(parents=True, exist_ok=True)
    print(json.dumps(verify(**vars(args)), indent=2))
