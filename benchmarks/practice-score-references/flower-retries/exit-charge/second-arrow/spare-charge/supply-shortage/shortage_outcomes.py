"""Independently measure the recorded entry distances, both routes through floor eight, and the six full games."""

import argparse
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from outcomes import (
    BOARDS,
    check_archive,
    circuit,
    compare,
    historic,
    play_archive,
    read,
    restore,
    write,
)


def nearest_supply(board):
    """Walk the pictured passages until the first stationary supply is reached."""
    start = board.index("@")
    paths = {start: [start]}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if board[cell] in "b>":
            return paths[cell]
        for dest in (cell - 30, cell + 30, cell - 1, cell + 1):
            if (
                0 <= dest < len(board)
                and abs(dest % 30 - cell % 30) <= 1
                and board[dest] != "#"
                and dest not in paths
            ):
                paths[dest] = paths[cell] + [dest]
                queue.append(dest)
    raise ValueError("No pictured stationary supply is reachable")


def photograph(archive, row):
    from agent import dungeon_scene

    digest = row["image_sha256"]
    jpeg = archive.extractfile(digest + ".jpg").read()
    assert sha256(jpeg).hexdigest() == digest
    pixels, hud = dungeon_scene(jpeg)
    assert "".join(pixels) == row["maze_tiles"] and hud == row["hud"]
    return dict(
        frame=row["frame"],
        seconds=row["seconds"],
        picture=digest,
        at=pixels.index("@"),
        **hud,
    )


def failed_entrance(rows, folder, event, archive):
    attempt = read(folder / "practice.json")["maze_attempts"][0]
    floor = attempt["depletion"]["floor"]
    end = attempt["depletion"]["frame"]
    first = next(
        r
        for r in rows
        if attempt["first_observed_frame"] <= r["frame"] <= end
        and r.get("maze_tiles")
        and r.get("hud")
        and r["hud"]["floor"] == floor
    )
    opening = photograph(archive, first)
    path = nearest_supply(first["maze_tiles"])
    distance = len(path) - 1
    assert (
        event["frame"] == end
        and event["entry_charge"] == opening["battery"]
        and event["nearest"] == distance
    )
    assert event["enabled_before"] is False and event["enabled_after"] == (
        distance > opening["battery"]
    )
    return dict(
        **opening,
        depleted_frame=end,
        distance=distance,
        path=path,
        stationary=first["maze_tiles"][path[-1]],
        recall_enabled=event["enabled_after"],
    )


def two_routes(first, second, archive):
    cm = compare(first, second)
    f = cm["first_different_control"]
    samples = []
    for frame in range(f - 4, f + 17, 4):
        sample = {}
        for name, rows in [("left_trial", first), ("shortage_trial", second)]:
            row = rows[frame // 4 - 1]
            obs = photograph(archive, row)
            receipt = rows[frame // 4]["previous"]
            assert (
                receipt["ok"]
                and receipt["tool"] == row["tool"]
                and receipt["frame"] == frame + 4
            )
            assert not any(
                receipt.get(k) for k in ("notice", "replaced", "dropped", "error")
            )
            sample[name] = dict(**obs, key=row["params"].get("key", row["tool"]))
        samples.append(sample)
    assert (
        samples[1]["left_trial"]["picture"] == samples[1]["shortage_trial"]["picture"]
    )
    first_floors = {}
    for name, rows in [("left_trial", first), ("shortage_trial", second)]:
        entries = {}
        for row in rows[f // 4 :]:
            hud = row.get("hud")
            if (
                not row.get("maze_tiles")
                or not hud
                or hud["score"] != hud["floor"] * hud["nutrients"]
            ):
                continue
            if hud["floor"] == 1:
                break
            if hud["floor"] >= 9:
                entries.setdefault(
                    str(hud["floor"]),
                    dict(
                        seconds=row["seconds"],
                        charge=hud["battery"],
                        food=hud["nutrients"],
                    ),
                )
        first_floors[name] = entries
    return dict(comparison=cm, photos=samples, following_floors=first_floors)


def outcomes(source):
    sys.path.insert(0, str(source.resolve()))
    ids = read(HERE / "identity.json")
    archived = read(HERE / "archive.json")
    games, pairs, gates, entries = {}, {}, {}, {}
    with (
        TemporaryDirectory() as folder,
        tarfile.open(HERE / "originals.tar.xz") as photos,
    ):
        root = Path(folder)
        for game, (day, _, minimum) in BOARDS.items():
            base = HERE.parents[1] / (game + ".tar.xz")
            parent, old = check_archive(
                base, root / (game + "-parent"), ids["parent"], day, 600
            )
            trial, new = play_archive(
                HERE / (game + ".tar.xz"), root / game, base, ids["trial"], day, 600
            )
            cm = compare(old, new)
            arc = archived[game]["decisions"]
            assert arc["notebook"] == ids["trial"] and cm[
                "first_different_control"
            ] == arc.get("frame")
            assert cm["matching_prefix"] == arc["matching_turns"]
            target = 957 if game == "september" else minimum
            games[game] = dict(parent=parent, trial=trial, target=target)
            gates[game] = trial["best_score"] >= target and (
                game != "september" or trial["highest_confirmed_floor"] >= 8
            )
            pairs[game] = cm
            if game in ("december", "september"):
                entries[game] = failed_entrance(
                    new, root / game, archived[game]["depletions"][0], photos
                )
            if game == "december":
                peak = max(
                    (
                        r["peak"]
                        for r in read(root / game / "practice.json")["maze_attempts"]
                        if r["peak"]
                    ),
                    key=lambda photo: photo["score"],
                )
                assert read(HERE / "december-score.json") == dict(
                    result=trial, photograph=peak
                )
                assert (HERE / "december-peak.jpg").read_bytes() == (
                    root / game / peak["image"]
                ).read_bytes()
                earlier = historic(
                    root / "historic", new, archived["earlier-december"]["decisions"]
                )
                assert earlier["peak"] == target
                restore(HERE.parent / "december.tar.xz", root / "left-trial", base)
                left = list(
                    map(
                        json.loads,
                        (root / "left-trial/turns.jsonl").read_text().splitlines(),
                    )
                )
                fork = two_routes(left, new, photos)
                _, repeat = play_archive(
                    HERE / "repeat.tar.xz",
                    root / "repeat",
                    None,
                    ids["trial"],
                    day,
                    390,
                )
                pairs["repeat"] = compare(new, repeat)
                assert pairs["repeat"]["matching_prefix"] == len(repeat)
        base = HERE.parent / "october-control.tar.xz"
        installed, old = check_archive(
            base, root / "october-control", ids["selected"], "2026-10-03", 600
        )
        trial, new = play_archive(
            HERE / "october.tar.xz",
            root / "october",
            base,
            ids["trial"],
            "2026-10-03",
            600,
        )
        assert (
            read(root / "october/practice.json")["seed"]
            == read(root / "october-control/practice.json")["seed"]
        )
        games["october"] = dict(
            selected=installed, trial=trial, target=installed["best_score"]
        )
        pairs["october"] = compare(old, new)
        gates["october"] = trial["best_score"] >= installed["best_score"]
    old = circuit(HERE.parents[1] / "regular.tar.xz", ids["parent"])
    new = circuit(HERE / "regular.tar.xz", ids["trial"])
    regular = {}
    for name, (before, card, gw, seed) in old.items():
        after, new_card, new_gw, new_seed = new[name]
        cm = compare(before, after)
        regular[name] = dict(
            comparison=cm,
            before=card["value"],
            after=new_card["value"],
            matched=(
                cm["matching_prefix"] == 149
                and card == new_card
                and gw == new_gw
                and seed == new_seed
            ),
        )
    gates["regular"] = all(s["matched"] for s in regular.values())
    pictured_paths = read(HERE.parent / "two-entrances.json")
    for game, label in [("december", "December 11"), ("september", "September 14")]:
        entry = entries[game]
        assert pictured_paths[label] == {
            "frame": entry["frame"],
            "picture": entry["picture"],
            "charge": entry["battery"],
            "distance": entry["distance"],
            "path": entry["path"],
        }
    return dict(
        games=games,
        pairs=pairs,
        entries=entries,
        fork=fork,
        older_game=earlier,
        regular=regular,
        gates=gates,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = outcomes(args.source)
    if args.write:
        write(HERE / "results.json", result)
    else:
        assert result == read(HERE / "results.json")
    for game, r in result["games"].items():
        print(
            game,
            r.get("parent", r.get("selected"))["best_score"],
            r["trial"]["best_score"],
            r["trial"]["decisions"],
        )
    print(result["gates"])
