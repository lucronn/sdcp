"""Re-read printed recipes, resource debits and the endpoints of each observed battle."""

from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "cave-building-spend"))
from fields import read_number

sys.path.insert(0, str(BENCH / "cave-practice-readback"))
from public_observer import CAVE_RECIPES, CAVE_SITE, applied, cave_tooltip, read_scene

vote = run_path(str(BENCH / "cavebots/reconciliation/pixels.py"))["cave_vote"]


def opening_tiles(record):
    first = next(row for row in record["turns"] if row["cave_scene"] == "battle")
    raw = (HERE / "pictures" / (first["image_sha256"] + ".jpg")).read_bytes()
    assert sha256(raw).hexdigest() == first["image_sha256"]
    scene, board, _ = read_scene(raw)
    assert scene == "battle" and first["seconds"] <= 2
    pixels = board.load()
    tiles = {}
    for y in range(28, 475, 32):
        for x in range(44, 784, 32):
            kind = vote(
                pixels[x, y],
                pixels[x, y - 6],
                pixels[x - 6, y],
                pixels[x + 6, y],
                pixels[x, y + 6],
            )
            if kind is not None:
                tiles[x, y] = kind
    return first, tiles


def payment(first, by_frame, policy, picture):
    begin, end = first["frame"], first["observed_frame"]
    turn, debit = by_frame[begin], by_frame[end]
    assert turn["tool"] == "press_key" and turn["params"] == {"key": "q"}
    order = policy[begin]["before"]
    x, y = policy[begin]["held"]["pointer"]
    hover = [round(x * 960 / 1600), round(y * 540 / 900)]
    assert hover == first["point"] == (order["hover"] or order["point"])
    board, before = picture(turn)
    assert cave_tooltip(board, hover, (8, 34), CAVE_SITE) == "site"
    recipe = cave_tooltip(board, hover, (64, 56), CAVE_RECIPES)
    assert recipe == first["recipe"]
    assert before == [first[k] for k in ("energy", "iron", "stone")]
    price = {"smelter": (3, 2, 5), "power": (0, 1, 6)}[recipe]
    assert all(x >= cost for x, cost in zip(before, price))
    grid = turn["grid_frames"]
    for frame in range(begin + grid, end + 1, grid):
        assert applied(
            by_frame[frame]["previous"],
            "press_key" if frame == begin + grid else "skip",
            frame - grid,
            frame,
        )
    _, after = picture(debit)
    assert after[2] == first["stone_after"] == before[2] - price[2]
    return dict(
        site=order["point"],
        recipe=recipe,
        before=before,
        after=after,
        offer_s=turn["seconds"],
        paid_s=debit["seconds"],
        offer_image=turn["image_sha256"],
        paid_image=debit["image_sha256"],
    )


def examine(record):
    by_frame = {r["frame"]: r for r in record["turns"]}
    policy = {s["frame"]: s for s in record["policy"]}
    folder = HERE / "pictures"

    def picture(turn):
        key = turn["image_sha256"]
        path = folder / (key + ".jpg")
        raw = path.read_bytes()
        assert sha256(raw).hexdigest() == key
        scene, board, hud = read_scene(raw)
        assert scene == "battle"
        return board, [read_number(hud, x, practice=True) for x in (123, 416, 749)]

    interval = record["practice"]["cave_survival"]["best_battle_hud_interval"]
    endpoints = {}
    for label in ("start", "end"):
        row = by_frame[interval[label + "_frame"]]
        assert interval["images"][label]["sha256"] == row["image_sha256"]
        _, balances = picture(row)
        endpoints[label] = dict(
            image=row["image_sha256"], balances=balances, seconds=row["seconds"]
        )

    spends = record["practice"]["cave_builds"]["verified"]
    payments = [payment(spend, by_frame, policy, picture) for spend in spends]
    first = next((p for p in payments if p["recipe"] == "smelter"), None)
    start, end = endpoints["start"], endpoints["end"]
    spent = sum(
        p["before"][2] - p["after"][2]
        for p in payments
        if start["seconds"] <= p["offer_s"] and p["paid_s"] <= end["seconds"]
    )
    change = None
    if start["balances"][2] is not None and end["balances"][2] is not None:
        change = end["balances"][2] - start["balances"][2] + spent
    return dict(
        battle=endpoints,
        first_smelter=first,
        payments=payments,
        stone_spent_in_interval=spent,
        stone_change_plus_verified_spending=change,
    )
