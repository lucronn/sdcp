"""Read the tooltip at the pictured third site when the contestant finished each inspection."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image
from verify import GAMES, HERE, read

sys.path.insert(0, str(HERE.parent / "cave-practice-readback"))
from public_observer import CAVE_RECIPES, CAVE_SITE, cave_ink, cave_tooltip

SITE = [460, 380]


def distances(crop, local):
    x, y = local[0] + 64, local[1] + 56
    ink = cave_ink(crop.crop((x - 2, y - 2, x + 26, y + 13))).convert("1")
    bits = [
        int.from_bytes(ink.crop((i, j, i + 24, j + 11)).tobytes(), "big")
        for i in range(5)
        for j in range(5)
    ]
    return {
        word: min((stencil ^ sample).bit_count() for sample in bits)
        for word, stencil in CAVE_RECIPES.items()
    }


def visits(assets=None):
    root = HERE / "tooltips"
    if assets is not None:
        root.mkdir(exist_ok=True)
    summary = {}
    for role in ("parent", "scoped"):
        name = "mac-followup-" + role
        game = read(GAMES / (name + ".json.gz"))
        purchases = [
            turn["cave_build_spend"]
            for turn in game["turns"]
            if "cave_build_spend" in turn
        ]
        decisions = []
        for step in game["policy"]:
            order, after = step["before"], step["after"]
            if not order or order["action"] != "inspect site" or order["point"] != SITE:
                continue
            if (
                after
                and after["action"] == "inspect site"
                and after["frame"] == order["frame"]
            ):
                continue
            hover = order["hover"] or order["point"]
            if (
                step["held"]["pointer"]
                != [round(hover[0] * 1600 / 960), round(hover[1] * 900 / 540)]
                or not step["balances"]
                or step["balances"][0] is None
            ):
                raise ValueError("Cannot verify the completed third-site inspection")
            assert step["frame"] > order["frame"] and step["picture"]
            # The relative origin reproduces both measured tooltip patches inside this bounded crop.
            left, top = hover[0] - 12, hover[1] + 16
            path = root / (step["picture"] + ".png")
            if assets is not None:
                src = assets / (step["picture"] + ".jpg")
                assert sha256(src.read_bytes()).hexdigest() == step["picture"]
                with Image.open(src) as original:
                    assert original.size == (1600, 900)
                    original.draft("RGB", (480, 270))
                    board = original.convert("RGB").resize(
                        (960, 540), Image.Resampling.BILINEAR
                    )
                board.crop((left, top, left + 420, top + 84)).save(path)
            with Image.open(path) as crop:
                assert crop.size == (420, 84)
                local = (hover[0] - left, hover[1] - top)
                site = bool(cave_tooltip(crop, local, (8, 34), CAVE_SITE))
                recipe = (
                    cave_tooltip(crop, local, (64, 56), CAVE_RECIPES) if site else None
                )
                ranks = distances(crop, local)
            energy, iron, stone = step["balances"][0]
            affordable = (recipe == "power" and iron >= 1 and stone >= 6) or (
                recipe == "smelter" and energy >= 3 and iron >= 2 and stone >= 5
            )
            purchase = step["action"]["tool"] == "press_key" and step["action"][
                "params"
            ] == {"key": "q"}
            assert purchase == affordable
            paid = next(
                (
                    event["observed_frame"]
                    for event in purchases
                    if event["frame"] == step["frame"]
                ),
                None,
            )
            decisions.append(
                {
                    "start": order["frame"],
                    "frame": step["frame"],
                    "hover": hover,
                    "site": site,
                    "recipe": recipe,
                    "recipe_distances_bits": ranks,
                    "balances": [energy, iron, stone],
                    "purchase": purchase,
                    "paid": paid,
                    "source": step["picture"],
                    "crop": sha256(path.read_bytes()).hexdigest(),
                }
            )
        assert decisions
        summary[role] = decisions
    indexed = {event["source"]: event for event in summary["scoped"]}
    for label in read(HERE / "visible-labels.json"):
        event = indexed[label["source"]]
        assert event["frame"] == label["frame"]
        event["printed_heading"] = label["heading"]
        event["printed_q"] = label["q"]
        if label["q"] == "Generator":
            event["printed_cost"] = {"iron": label["iron"], "stone": label["stone"]}
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path)
    args = parser.parse_args()
    print(json.dumps(visits(args.assets), indent=2))
