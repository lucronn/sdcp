"""Check every Q, including printed generator offers the original practice observer missed."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
RECIPE = HERE.parents[1]
BENCH = RECIPE.parent
sys.path.insert(0, str(RECIPE))
from generator import printed_generator

sys.path.insert(0, str(BENCH / "cave-building-spend"))
from fields import read_number

sys.path.insert(0, str(BENCH / "cave-practice-readback"))
from public_observer import CAVE_RECIPES, CAVE_SITE, applied, cave_tooltip, read_scene


def check(name, assets=None, *, study=HERE, identity=None, expected_date="2026-09-06"):
    game = json.loads(
        gzip.decompress((study / "games" / (name + ".json.gz")).read_bytes())
    )
    if identity is None:
        identity = (
            HERE / "combined.json" if name == "mac-combined" else RECIPE / "direct.json"
        )
    ids = json.loads(identity.read_bytes())
    practice = game["practice"]
    assert game["source"] == practice["source_sha256"] == ids["agent"]
    assert game["ready"] == practice["notebook_sha256"] == ids["candidate"]
    assert sha256((RECIPE / "generator.py").read_bytes()).hexdigest() == ids["reader"]
    assert pl.read_parquet(study / "games" / (name + ".parquet")).to_dicts() == [
        practice["gateway_row"]
    ]
    [official] = game["official"]
    assert official["status"] == "ok" and official["steps"] == practice["steps"] == len(
        game["turns"]
    )
    assert (
        official["seed"] == practice["seed"]
        and practice["practice_date"] == expected_date
    )
    rows = {t["frame"]: t for t in game["turns"]}
    policy = {s["frame"]: s for s in game["policy"]}
    assert rows.keys() == policy.keys()
    digs = []
    for turn in rows.values():
        result = turn.get("dig_outcome", {})
        if result.get("outcome") != "excavated":
            continue
        first, a, b = result["pictures"]
        assert (
            first["frame"]
            == result["click_frame"]
            < a["frame"]
            < b["frame"]
            <= turn["frame"]
        )
        assert rows[first["frame"]]["tool"] == "click"
        assert a["stone"] > first["stone"] and b["stone"] > first["stone"]
        assert all(
            item["sha256"] == rows[item["frame"]]["image_sha256"]
            for item in (first, a, b)
        )
        digs.append(first["frame"])
    assert len(set(digs)) == len(digs) == practice["cave_digs"]["excavated"]

    def read_picture(frame):
        step, turn = policy[frame], rows[frame]
        h = turn["image_sha256"]
        assert (
            step["picture"] == h
            and game["images"]["policy/pictures/" + h + ".jpg"] == h + ".jpg"
        )
        path = study / "pictures" / (h + ".jpg")
        if assets is not None and not path.exists():
            data = (assets / path.name).read_bytes()
            assert sha256(data).hexdigest() == h
            path.write_bytes(data)
        data = path.read_bytes()
        assert sha256(data).hexdigest() == h
        scene, board, hud = read_scene(data)
        assert scene == "battle"
        return board, [read_number(hud, x, practice=True) for x in (123, 416, 749)]

    payments = []
    orders = []
    for frame, row in rows.items():
        if (row["tool"], row["params"]) != ("press_key", {"key": "q"}):
            continue
        step = policy[frame]
        previous = step["before"]
        expected = step["after"]["tile"]
        point = previous["hover"] or previous["point"]
        px, py = step["held"]["pointer"]
        assert previous["action"] == "inspect site" and point == [
            round(px * 0.6),
            round(py * 0.6),
        ]
        board, before = read_picture(frame)
        assert cave_tooltip(board, point, (8, 34), CAVE_SITE) == "site"
        short = cave_tooltip(board, point, (64, 56), CAVE_RECIPES)
        full = printed_generator(board, point)
        recipe = "power" if full else short
        assert expected == recipe and before == step["balances"][-1]
        cost = {"smelter": (3, 2, 5), "power": (0, 1, 6)}[recipe]
        assert all(a >= b for a, b in zip(before, cost))
        offer = dict(
            frame=frame,
            seconds=row["seconds"],
            site=previous["point"],
            recipe=recipe,
            short_reader=short,
            full_generator=full,
            balances=before,
            image=row["image_sha256"],
        )
        orders.append(offer)
        grid = row["grid_frames"]
        for later in range(frame + grid, frame + round(row["fps"] * 1.6) + 1, grid):
            if later not in rows:
                break
            next_turn = rows[later]
            receipt = next_turn["previous"]
            if not applied(
                receipt,
                "press_key" if later == frame + grid else "skip",
                later - grid,
                later,
            ):
                break
            if not policy[later]["picture"]:
                break
            _, after = read_picture(later)
            if after[2] == before[2] - cost[2]:
                payments.append(
                    dict(
                        offer=frame,
                        frame=later,
                        paid_s=next_turn["seconds"],
                        recipe=recipe,
                        balances=after,
                        image=next_turn["image_sha256"],
                    )
                )
                break
            if next_turn["tool"] != "skip":
                break
    return dict(
        turns=len(rows),
        errors=sum(practice[k] for k in ["agent_errors", "refused", "dropped"]),
        digs=practice["cave_digs"]["excavated"],
        reported_paid=len(practice["cave_builds"]["verified"]),
        battle_s=practice["cave_survival"]["best_battle_hud_interval"]["duration_s"],
        official_score=official["score"],
        orders=orders,
        payments=payments,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path)
    args = parser.parse_args()
    verify = run_path(str(HERE / "verify.py"))
    records = {
        name: verify["read"](HERE / "games" / (name + ".json.gz"))
        for name in ("mac-control", "mac-trial", "mac-combined", "mac-recipe")
    }
    pairs = {
        f"{a} to {b}": verify["comparison"](records[a], records[b], max_seconds=59.8)
        for a, b in [
            ("mac-control", "mac-recipe"),
            ("mac-trial", "mac-combined"),
            ("mac-recipe", "mac-combined"),
        ]
    }
    print(
        json.dumps(
            dict(
                games={
                    name: check(name, args.assets)
                    for name in ("mac-combined", "mac-recipe")
                },
                comparisons=pairs,
            ),
            indent=2,
        )
    )
