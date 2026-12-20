"""Reread the four games' counters from the original delivered JPEGs."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image

BENCH = next(p for p in Path(__file__).resolve().parents if p.name == "benchmarks")
sys.path[:0] = [str(BENCH / d) for d in ("four-games", "ship-motion", "maze-exits", "cave-practice-readback", ".")]
from maze_pixels import counters
from practice_hud import pictured_panel, read_panel
from public_observer import CAVE_RECIPES, CAVE_SITE, applied, cave_number, cave_tooltip, read_scene
from race_score import read_race_score
from road_pixels import track_image

CAVE_SECONDS = run_path(str(BENCH / "four-games/check.py"))["cave_seconds"]


def maze(jpeg):
    with Image.open(BytesIO(jpeg)) as image:
        return counters(image.convert("RGB"))


def reread(game, files, turns, outcome):
    prefix = f"games/{game}/"
    last = json.loads(files[prefix + "last-hud.json"])

    def picture(name, frame):
        data = files[prefix + name]
        assert sha256(data).hexdigest() == turns[frame]["image_sha256"]
        return data

    jpeg = picture("last-hud.jpg", last["frame"])
    if game == "off_line":
        _, score = read_race_score(track_image(jpeg))
        peak = files[prefix + "race-peak.jpg"]
        assert sha256(peak).hexdigest() in {r["image_sha256"] for r in turns.values()}
        _, best = read_race_score(track_image(peak))
        assert score == outcome["last_points"] and best == outcome["points"]
        return dict(last=score, peak=best)
    if game == "blarglike":
        final = maze(jpeg)
        best = json.loads(files[prefix + "best.json"])
        peak = maze(picture("best.jpg", best["frame"]))
        assert all(last[k] == v for k, v in final.items()) and all(best[k] == v for k, v in peak.items())
        assert peak["score"] == outcome["points"]
        return dict(last=final, peak=peak)
    if game == "asteroid_capitalist":
        hud = read_panel(pictured_panel(jpeg))
        assert hud["cash"] == last["cash"] == outcome["last_dollars"] and hud["ships"] == last["ships"]
        return dict(last_cash=hud["cash"], last_ships=hud["ships"])

    assert game == "cavebots"
    scene = read_scene(jpeg)[0]
    assert (scene == "battle") == (outcome["last_scene"] == "battle")
    episode = json.loads(files[prefix + "practice.json"])
    purchases = []
    for purchase in episode["cave_builds"]["verified"]:
        offer, received, spent = (purchase[k] for k in ("frame", "applied_frame", "observed_frame"))
        row = turns[offer]
        assert (row["tool"], row["params"]) == ("press_key", {"key": "q"})
        assert applied(turns[received]["previous"], "press_key", offer, received)
        offer_jpeg = picture(row["cave_build_offer"]["image"], offer)
        spent_jpeg = picture(purchase["image"], spent)
        _, board, hud = read_scene(offer_jpeg)
        point = purchase["point"]
        assert cave_tooltip(board, point, (8, 34), CAVE_SITE) == "site"
        recipe = cave_tooltip(board, point, (64, 56), CAVE_RECIPES)
        assert recipe == purchase["recipe"]
        before = cave_number(hud, 749)
        after = cave_number(read_scene(spent_jpeg)[2], 749)
        if before != purchase["stone"] or after != purchase["stone_after"]:
            raise ValueError(f"Stone counter disagrees with the purchase on frames {offer} and {spent}")
        assert before - after == purchase["cost"]
        purchases.append(dict(recipe=recipe, offer_frame=offer, spend_frame=spent, stone_before=before, stone_after=after))
    assert len(purchases) == outcome["paid_buildings"]
    interval = episode["cave_survival"]["best_battle_hud_interval"]
    scenes = (dict(frame=r["frame"], scene=r.get("cave_scene")) for r in turns.values())
    duration, observed = CAVE_SECONDS(scenes, [])
    assert observed and duration == interval["duration_s"] == outcome["longest_observed_battle_s"]
    for edge, img in interval["images"].items():
        assert read_scene(picture(img["image"], interval[edge + "_frame"]))[0] == "battle"
    return dict(last_scene=scene, longest_observed_battle_s=duration, purchases=purchases)
