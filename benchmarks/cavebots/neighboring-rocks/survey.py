"""Join a requested rock's four neighbors to the later excavation or warning."""

import argparse
import json
import sys
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "reconciliation"))
from pixels import CAVE_BLOCK_PROBES, cave_ink, cave_rock, cave_vote, warning

sys.path.insert(0, str(BENCH / "cave-counter-strokes"))

CENTERS = {(x, y) for y in range(28, 475, 32) for x in range(44, 784, 32)}
DIRECTIONS = ((0, -32), (32, 0), (0, 32), (-32, 0))


def grid_kind(board, point):
    x, y = point
    colors = [board.getpixel((x + dx, y + dy)) for dx, dy in CAVE_BLOCK_PROBES]
    kind = cave_vote(*colors)
    return kind, sum(cave_rock(c) == kind for c in colors)


def applied(before, after):
    receipt = after["previous"]
    first, last = before["frame"], after["frame"]
    ran, received = receipt.get("run_frame"), receipt.get("received_frame")
    return (
        last - first == 4
        and after["seconds"] > before["seconds"]
        and receipt.get("ok") is True
        and receipt.get("frame") == last
        and receipt.get("tool") == before["tool"]
        and not any(receipt.get(k) for k in ("error", "replaced", "dropped", "notice"))
        and type(ran) is int
        and type(received) is int
        and first < ran <= received <= last
    )


def readers():
    """Load the archived counter readers only when a scorecard needs them."""
    from optical import readers as counter_readers

    return counter_readers()


def run_survey(run):
    rows = [
        json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()
    ]
    packets = json.loads((run / "pictures.json").read_bytes())
    practice = json.loads((run / "practice.json").read_bytes())
    official = json.loads((run / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ][0]
    assert practice["game"] == "cavebots" and practice["seed"] == official["seed"]
    assert (packets[0]["info"]["width"], packets[0]["info"]["height"]) == (1600, 900)
    assert len(rows) == len(packets) == practice["steps"]
    assert [(r["frame"], r["image_sha256"]) for r in rows] == [
        (p["frame"], p["image"]) for p in packets
    ]
    assert all(r["fps"] == 20 and r["grid_frames"] == 4 for r in rows)
    stone_reader = readers()[1]

    @lru_cache(maxsize=16)
    def board(key):
        raw = (run / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        with Image.open(BytesIO(raw)) as pic:
            assert pic.size == (1600, 900)
            pic.draft("RGB", (480, 270))
            return pic.convert("RGB").resize((960, 540), Image.Resampling.BILINEAR)

    def stone(view):
        return stone_reader(cave_ink(view.crop((749, 498, 829, 526))), 0)

    clicks = []
    for i, r in enumerate(rows):
        if r["tool"] != "click" or r.get("cave_scene") != "battle":
            continue
        pointer = [r["params"]["x"], r["params"]["y"]]
        point = tuple(round(c * 0.6) for c in pointer)
        if point not in CENTERS or [round(c * 5 / 3) for c in point] != pointer:
            continue
        view = board(r["image_sha256"])
        kind, votes = grid_kind(view, point)
        if not kind or votes < 3:
            continue
        x, y = point
        neighbors = []
        for dx, dy in DIRECTIONS:
            other = x + dx, y + dy
            neighbors.append(
                grid_kind(view, other)[0] if other in CENTERS else "outside"
            )
        initial = stone(view)
        previous = {"dug": None, "refused": None}
        witnessed = {}
        ack = False
        for j in range(i + 1, len(rows)):
            after = rows[j]
            if (
                after.get("cave_scene") != "battle"
                or not applied(rows[j - 1], after)
                or packets[j]["held"].get("pointer") != pointer
            ):
                break
            ack = True
            pic = board(after["image_sha256"])
            after_kind, agree = grid_kind(pic, point)
            balance = stone(pic)
            observed = {
                "dug": initial is not None
                and balance is not None
                and balance > initial
                and after_kind != kind,
                "refused": after_kind == kind
                and agree >= 3
                and warning(pic.crop((x + 6, y + 31, x + 144, y + 47))),
            }
            for outcome, yes in observed.items():
                if yes and previous[outcome] is not None and outcome not in witnessed:
                    witnessed[outcome] = [previous[outcome], after["frame"]]
                previous[outcome] = after["frame"] if yes else None
            if after["tool"] != "skip":
                break
        outcome = (
            next(iter(witnessed))
            if len(witnessed) == 1
            else "conflict"
            if witnessed
            else "unverified"
        )
        clicks.append(
            {
                "frame": r["frame"],
                "seconds": r["seconds"],
                "point": point,
                "kind": kind,
                "stone": initial,
                "neighbors": neighbors,
                "known": sum(n not in (None, "outside") for n in neighbors),
                "edge": "outside" in neighbors,
                "acknowledged": ack,
                "outcome": outcome,
                "witnesses": witnessed,
                "image": r["image_sha256"],
            }
        )
    counts = {
        str(n): dict(
            Counter(
                c["outcome"]
                for c in clicks
                if c["known"] == n and not c["edge"] and c["acknowledged"]
            )
        )
        for n in range(5)
    }
    cadence = official["cadence_stats"]
    clean = (
        [r["frame"] for r in rows] == list(range(4, 2400, 4))
        and practice["game_s"] == 120
        and practice["wall_capped_s"] is None
        and cadence["replies"] == len(rows)
        and all(applied(a, b) for a, b in zip(rows, rows[1:]))
        and not official["action_errors"]
        and not practice["agent_errors"]
        and not any(
            cadence.get(k, 0)
            for k in ("refused", "dropped", "replaced", "relaunches", "reloads")
        )
    )
    return {
        "notebook": practice["notebook_sha256"],
        "day": practice["practice_date"],
        "seed": practice["seed"],
        "replies": len(rows),
        "clean": clean,
        "raw_score": official["score"],
        "interior": counts,
        "clicks": clicks,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    print(json.dumps(run_survey(cli.parse_args().run), indent=2))
