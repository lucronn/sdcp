"""Check the four dated games, the fresh October pair, and the original pictures at the December turn."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from bundles import HERE, restore

sys.path.insert(0, str(HERE.parent))
from verify import (
    BOARDS,
    OLDER_DECEMBER,
    check_archive,
    circuit,
    compare,
    read,
    score,
    unpack,
    write,
)


def play_archive(archive, folder, base, identity, day, seconds):
    restore(archive, folder, base)
    return score(folder, identity, day, seconds)


def entry_after(rows, fork, floor):
    for row in rows[fork // 4 :]:
        hud = row.get("hud")
        if (
            row.get("maze_tiles")
            and hud
            and hud["floor"] == floor
            and hud["score"] == hud["floor"] * hud["nutrients"]
        ):
            return dict(
                frame=row["frame"],
                seconds=row["seconds"],
                floor=floor,
                food=hud["nutrients"],
                charge=hud["battery"],
                score=hud["score"],
                picture=row["image_sha256"],
            )
    raise ValueError(f"No pictured entry to floor {floor} after frame {fork}")


def junction(parent, trial, record):
    from agent import dungeon_scene, _waypoint_charge

    (event,) = record["handoffs"]
    frame = event["frame"]
    i = frame // 4 - 1
    assert parent[i]["image_sha256"] == trial[i]["image_sha256"]
    board = trial[i]["maze_tiles"]
    start = board.index("@")
    stairs = board.index(">")
    assert board[event["first_landing"]] == "." and event["first_landing"] == start - 1
    walls = bytes(c == "#" for c in board)
    batteries = tuple(i for i, c in enumerate(board) if c == "b")
    fixed = _waypoint_charge(
        walls, batteries, start - 1, stairs, trial[i]["hud"]["battery"] - 1
    )[0]
    assert fixed == event["fixed_exit"] and fixed >= event["reserve"] + 10
    assert (
        parent[i]["params"]["key"] == event["recalled"]
        and trial[i]["params"]["key"] == event["ordinary"]
    )
    timeline = []
    with tarfile.open(HERE / "junction-pictures.tar.xz") as photos:
        for f in range(frame - 4, frame + 33, 4):
            moment = dict(frame=f, seconds=f / 20)
            for label, rows in [("parent", parent), ("trial", trial)]:
                row = rows[f // 4 - 1]
                digest = row["image_sha256"]
                jpeg = photos.extractfile(digest + ".jpg").read()
                assert sha256(jpeg).hexdigest() == digest
                cells, hud = dungeon_scene(jpeg)
                assert "".join(cells) == row["maze_tiles"] and hud == row["hud"]
                receipt = rows[f // 4]["previous"]
                assert (
                    receipt["ok"] is True
                    and receipt["frame"] == f + 4
                    and receipt["tool"] == row["tool"]
                )
                assert not any(
                    receipt.get(k) for k in ("error", "dropped", "notice", "replaced")
                )
                moment[label] = dict(
                    player=cells.index("@"),
                    picture=digest,
                    control=row["params"].get("key", row["tool"]),
                    **hud,
                )
            timeline.append(moment)
    landed = next(t for t in timeline if t["parent"]["player"] != t["trial"]["player"])
    assert (
        landed["parent"]["player"] == start - 30
        and landed["trial"]["player"] == start - 1
    )
    floor = trial[i]["hud"]["floor"]
    room = {
        label: entry_after(rows, frame, floor + 1)
        for label, rows in [("parent", parent), ("trial", trial)]
    }
    return dict(
        **event,
        first_different_position=landed["frame"],
        pictures=timeline,
        next_floor=room,
    )


def historic(folder, trial, archived):
    from dungeon_movement import pictured_hud

    unpack(OLDER_DECEMBER, folder)
    meta = read(folder / "practice.json")
    old = list(map(json.loads, (folder / "turns.jsonl").read_text().splitlines()))
    assert (
        meta["practice_date"] == "2026-12-11"
        and meta["game_s"] == 600
        and meta["steps"] == len(old) == 2999
    )
    assert not any(
        meta[k] for k in ("agent_errors", "dropped", "refused", "wall_capped_s")
    )
    peak = max(
        (a["peak"] for a in meta["maze_attempts"] if a["peak"]),
        key=lambda v: v["score"],
    )
    photo = (folder / peak["image"]).read_bytes()
    assert (
        sha256(photo).hexdigest()
        == old[peak["frame"] // 4 - 1]["image_sha256"]
        == peak["sha256"]
    )
    assert pictured_hud(photo) == {
        k: peak[k] for k in ("battery", "floor", "nutrients", "score")
    }
    cm = compare(old, trial)
    assert (
        cm["first_different_control"] == archived.get("frame")
        and cm["matching_prefix"] == archived["matching_turns"]
    )
    f = cm["first_different_control"]
    out = dict(peak=peak["score"], peak_seconds=peak["seconds"], comparison=cm)
    if f:
        a, b = old[f // 4 - 1], trial[f // 4 - 1]
        assert a["image_sha256"] == b["image_sha256"]
        out.update(
            frame=f,
            seconds=f / 20,
            older=a["params"].get("key", a["tool"]),
            trial=b["params"].get("key", b["tool"]),
            picture=b["image_sha256"],
            hud=b["hud"],
        )
    return out


def four_games(ids):
    old = circuit(HERE.parent / "regular.tar.xz", ids["parent"])
    new = circuit(HERE / "regular.tar.xz", ids["trial"])
    result = {}
    for game, (rows, card, gateway, seed) in old.items():
        other, updated, new_gateway, new_seed = new[game]
        comparison = compare(rows, other)
        assert new_seed == seed
        result[game] = dict(
            comparison=comparison,
            before=card["value"],
            after=updated["value"],
            matched=(
                comparison["matching_prefix"] == 149
                and card == updated
                and gateway == new_gateway
            ),
        )
    return result


def outcomes(source):
    sys.path.insert(0, str(source.resolve()))
    ids = read(HERE / "identity.json")
    archived = read(HERE / "archive.json")
    games, pairs, gates = {}, {}, {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for game, (day, _, target) in BOARDS.items():
            base = HERE.parent / (game + ".tar.xz")
            a, old = check_archive(
                base, root / (game + "-parent"), ids["parent"], day, 600
            )
            b, new = play_archive(
                HERE / (game + ".tar.xz"), root / game, base, ids["trial"], day, 600
            )
            cm = compare(old, new)
            traced = archived[game]["decisions"]
            assert (
                traced["notebook"] == ids["trial"]
                and cm["matching_prefix"] == traced["matching_turns"]
            )
            assert cm["first_different_control"] == traced.get("frame")
            threshold = 957 if game == "september" else target
            games[game] = dict(parent=a, trial=b, target=threshold)
            pairs[game] = cm
            gates[game] = b["best_score"] >= threshold and (
                game != "september" or b["highest_confirmed_floor"] >= 8
            )
            if game == "december":
                fork = junction(old, new, archived[game])
                earlier = historic(
                    root / "historic", new, archived["earlier-december"]["decisions"]
                )
                for tag, role, reference, budget in [
                    ("fork-control", "parent", old, 153),
                    ("repeat", "trial", new, 189),
                ]:
                    _, short = play_archive(
                        HERE / (tag + ".tar.xz"),
                        root / tag,
                        None,
                        ids[role],
                        day,
                        budget,
                    )
                    pairs[tag] = compare(reference, short)
                    assert pairs[tag]["matching_prefix"] == len(short)
                assert earlier["peak"] == threshold
        base = HERE / "october-control.tar.xz"
        a, old = check_archive(
            base, root / "october-control", ids["selected"], "2026-10-03", 600
        )
        b, new = play_archive(
            HERE / "october-trial.tar.xz",
            root / "october-trial",
            base,
            ids["trial"],
            "2026-10-03",
            600,
        )
        for folder in ("october-control", "october-trial"):
            assert (
                read(root / folder / "practice.json")["seed"]
                == read(root / "october-control/practice.json")["seed"]
            )
        games["october"] = dict(selected=a, trial=b, target=a["best_score"])
        pairs["october"] = compare(old, new)
        gates["october"] = b["best_score"] >= a["best_score"]
    regular = four_games(ids)
    gates["regular"] = all(r["matched"] for r in regular.values())
    return dict(
        games=games,
        pairs=pairs,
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
    report = outcomes(args.source)
    if args.write:
        write(HERE / "results.json", report)
    else:
        assert report == read(HERE / "results.json")
    for game, r in report["games"].items():
        print(
            game,
            r.get("parent", r.get("selected"))["best_score"],
            r["trial"]["best_score"],
            r["trial"]["decisions"],
        )
    print(report["gates"])
