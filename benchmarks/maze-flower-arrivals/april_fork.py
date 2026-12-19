"""Check the three actual April visits and independently price the two possible exits."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
from evaluate import arrived, first_moves, window
from verify import available, board, read_picture

HERE = Path(__file__).resolve().parent


def reserve_from_crossings(game, folder):
    attempt = game["attempts"][2]
    lo, hi = attempt["opening"]["frame"], attempt["depletion"]["frame"]
    rooms = {}
    for row in game["turns"]:
        if lo <= row["frame"] <= hi and board(row):
            rooms.setdefault(row["hud"]["floor"], row)
    (depleted,) = [r for r in game["turns"] if r["frame"] == hi]
    assert hi == 6824 and not depleted.get("maze_tiles")
    photo = folder / "pictures" / (depleted["image_sha256"] + ".jpg")
    assert sha256(photo.read_bytes()).hexdigest() == attempt["depletion"]["sha256"]
    layout, hud = read_picture(photo)
    assert hud == depleted["hud"] and hud["battery"] == 0 and hud["floor"] == 15
    assert len(layout) == 600 and layout.count("@") == layout.count(">") == 1
    later = next(
        r
        for r in game["turns"]
        if hi < r["frame"] < 8760 and board(r) and r["hud"]["floor"] == 11
    )
    assert later["maze_tiles"].replace("f", ".") == rooms[11]["maze_tiles"].replace(
        "f", "."
    )
    target = 1
    costs = []
    for floor in range(15, 10, -1):
        start = rooms[floor]
        stationary = next(
            (c for c in range(1, 51) if available(start["maze_tiles"], c) >= target),
            None,
        )
        gain = (
            rooms[floor + 1]["hud"]["battery"] - start["hud"]["battery"]
            if floor < 15
            else None
        )
        costs.append(
            dict(
                floor=floor,
                frame=start["frame"],
                required_exit=target,
                minimum_stationary_entry=stationary,
                observed_charge_change=gain,
            )
        )
        entries = ([stationary] if stationary is not None else []) + (
            [max(1, target - gain)] if gain is not None else []
        )
        assert entries
        target = min(entries)
    assert costs[-1]["required_exit"] == 31
    return costs


def check():
    root = HERE / "april"
    with gzip.open(root / "run.json.gz") as src:
        game = json.load(src)
    rows = {r["frame"]: r for r in game["turns"]}
    events = json.loads((root / "arrivals.json").read_bytes())
    restored = json.loads((HERE / "restored-mac.json").read_bytes())
    assert restored == json.loads((HERE / "restored-linux.json").read_bytes())
    baseline = None
    visits = []
    for f in (1604, 6148, 8760):
        ident, pos = arrived(rows, f)
        if baseline is None:
            baseline = ident
        assert ident == baseline and pos == 367
        r, holding, end = window(rows, f, 0, 8)
        assert r["params"] == {"key": "ArrowUp"} and holding["tool"] == "skip"
        assert (
            holding["maze_tiles"] == r["maze_tiles"]
            and end["maze_tiles"].index("@") == pos - 30
        )
        assert r["maze_tiles"][pos + 1] == "." and end["maze_tiles"][pos + 1] == "f"
        assert (
            r["hud"]["nutrients"] == end["hud"]["nutrients"]
            and end["hud"]["battery"] == r["hud"]["battery"] - 1
        )
        digests = []
        for k in (f - 8, f - 4, f, f + 4, f + 8):
            original = rows[k]
            h = original["image_sha256"]
            p = root / "pictures" / (h + ".jpg")
            assert sha256(p.read_bytes()).hexdigest() == h
            assert read_picture(p) == (original["maze_tiles"], original["hud"])
            digests.append(h)
        assert any(
            e["kind"] == "sample" and e["frame"] == f and e["arrival"] == "ArrowRight"
            for e in events
        )
        costs = first_moves(r["maze_tiles"], r["hud"]["battery"])
        visits.append(
            dict(
                frame=f,
                charge=r["hud"]["battery"],
                food=r["hud"]["nutrients"],
                ordinary_exit=costs["ArrowUp"],
                alternative_miss_exit=costs["ArrowRight"],
                picture=r["image_sha256"],
                after=end["image_sha256"],
                checked_frames=len(digests),
            )
        )
    assert (visits[-1]["ordinary_exit"], visits[-1]["alternative_miss_exit"]) == (
        31,
        29,
    )
    for early, late in zip(visits, visits[1:]):
        assert any(
            row.get("hud") and row["hud"]["floor"] != 11
            for stamp, row in rows.items()
            if early["frame"] < stamp < late["frame"]
        )
    assert not any(e["kind"] == "choice" for e in events)
    return dict(
        visits=visits,
        actual_interceptions=0,
        reserve_replay=restored["april"]["fork"],
        prior_room_costs=reserve_from_crossings(game, root),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
