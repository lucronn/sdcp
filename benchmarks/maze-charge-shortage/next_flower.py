"""Check whether earlier visits predict a pictured flower stepping next to a just-collected battery."""

from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
from verify import ARROWS, accepted, first_moves


def board(row):
    tiles = row.get("maze_tiles") or ""
    return (
        tiles if len(tiles) == 600 and tiles.count("@") == tiles.count(">") == 1 else ""
    )


def valid(older, newer):
    return (
        newer["frame"] == older["frame"] + 4
        and older.get("grid_frames") == newer.get("grid_frames") == 4
        and accepted(newer, older)
    )


def scan(turns):
    rows = {r["frame"]: r for r in turns}
    history = defaultdict(list)
    offers = []
    current_floor = None
    visit = 0
    for f, now in rows.items():
        if not now.get("hud") or not board(now):
            continue
        floor = now["hud"]["floor"]
        if current_floor != floor:
            visit += 1
            current_floor = floor
        old, held = rows.get(f - 8), rows.get(f - 4)
        if not old or not held or not valid(old, held) or not valid(held, now):
            continue
        b = board(now)
        p = b.index("@")
        a = board(old)
        direction = old["params"].get("key")
        ordinary = now["params"].get("key")
        if (
            not a
            or board(held) != a
            or a[p] != "b"
            or old["tool"] != "press_key"
            or direction not in ARROWS
            or a.index("@") + ARROWS[direction] != p
            or held["tool"] != "skip"
            or now["tool"] != "press_key"
            or ordinary not in ARROWS
        ):
            continue
        oh, h = old["hud"], now["hud"]
        if not (
            oh == held["hud"]
            and oh["floor"] == floor
            and oh["nutrients"] == h["nutrients"]
            and oh["battery"] + 5 == h["battery"] < 49
        ):
            continue
        key = (floor, a, direction, b, ordinary)
        neighbors = {
            k: p + d
            for k, d in ARROWS.items()
            if 0 <= p + d < len(b) and abs(p % 30 - (p + d) % 30) <= 1
        }
        if (
            ordinary not in neighbors
            or any(b[n] == "f" for n in neighbors.values())
            or b[neighbors[ordinary]] != "."
        ):
            continue
        previous = [
            r for r in history[key] if r["visit"] < visit and r["frame"] + 8 < f
        ]
        distinct = {r["visit"]: r for r in previous}
        earlier = list(distinct.values())[-2:]
        pred = None
        if (
            len(earlier) == 2
            and earlier[0]["arrivals"] == earlier[1]["arrivals"]
            and len(earlier[0]["arrivals"]) == 1
        ):
            [k] = earlier[0]["arrivals"]
            if k != ordinary and first_moves(b, h["battery"]).get(k, -1) > 0:
                pred = k
        wait, new = rows.get(f + 4), rows.get(f + 8)
        known = bool(
            wait
            and new
            and valid(now, wait)
            and valid(wait, new)
            and board(wait) == b
            and wait["hud"] == h
            and wait["tool"] == "skip"
            and board(new)
            and new["hud"]["floor"] == floor
            and new["hud"]["nutrients"] == h["nutrients"]
            and new["hud"]["battery"] == h["battery"] - 1
            and board(new).index("@") == neighbors[ordinary]
        )
        if known:
            seen = [
                k for k, n in neighbors.items() if b[n] == "." and board(new)[n] == "f"
            ]
        else:
            seen = None
        if pred:
            offers.append(
                dict(
                    frame=f,
                    visit=visit,
                    earlier=[r["frame"] for r in earlier],
                    player=p,
                    ordinary=ordinary,
                    neighbor=neighbors[pred],
                    first_step=pred,
                    charge=h["battery"],
                    source_pictures=[
                        [
                            rows[q["frame"]]["image_sha256"],
                            rows[q["frame"] + 8]["image_sha256"],
                        ]
                        for q in earlier
                    ],
                    current_picture=now["image_sha256"],
                    ordinary_successor_picture=new["image_sha256"] if known else None,
                    observed_arrivals=seen,
                    ordinary_successor_matches=(pred in seen)
                    if seen is not None
                    else None,
                )
            )
        if known:
            history[key].append(dict(visit=visit, frame=f, arrivals=seen))
    return offers


def load(path):
    if path.suffix == ".gz":
        with gzip.open(path) as f:
            return json.load(f)["turns"]
    return [json.loads(l) for l in path.read_bytes().splitlines() if l.endswith(b"}")]


if __name__ == "__main__":
    paths = [Path(s) for s in sys.argv[1:]] or [
        HERE / d / "run.json.gz" for d in ("april", "september")
    ]
    print(json.dumps({p.parent.name: scan(load(p)) for p in paths}, indent=2))
