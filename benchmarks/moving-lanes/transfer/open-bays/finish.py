"""Verify a final bridge landing when the game ends without spawning a sixth frog."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "multiple-frogs"), str(HERE.parent)]
from bridge_review import review
from score import bay_bounds


def white_letters(photo):
    with Image.open(photo) as image:
        return (np.asarray(image.crop((344, 11, 523, 45)).convert("RGB")) > 225).all(axis=2)


def final_landing(game, bridge):
    full = next((index for index, change in enumerate(bridge)
                 if change["bays"] == [1, 2, 3, 4, 5]), None)
    if full is None:
        return None
    if full == 0 or len(bridge[full - 1]["bays"]) != 4:
        raise ValueError("The final landing needs a pictured change from four occupied bays to five")
    (bay,) = set(bridge[full]["bays"]) - set(bridge[full - 1]["bays"])
    packets = json.loads((game / "pictures.json").read_bytes())
    frames = {round(t * 20): key for packet in packets for t, key in packet["recent"]}
    directory = game / "pictures"
    def picture(frame):
        return directory / (frames[frame] + ".jpg")
    template = HERE / "five-home.jpg"
    assert sha256(template.read_bytes()).hexdigest() == "e9beac30ad60fc9953ea70ef4f9d87dc938a3cb39d5f4a1c73f38e75af3a64cb"
    reference = white_letters(template)
    tick = bridge[full]["frame"]
    similarities = []
    for frame in (tick, tick + 1):
        glyphs = white_letters(picture(frame))
        similarities.append(float((glyphs & reference).sum() / (glyphs | reference).sum()))
    if min(similarities) < .90:
        return {"bay": bay, "occupied_frame": tick, "win_text_confirmed": False,
                "letter_overlap": similarities, "path_confirmed": False}
    left, right = bay_bounds(picture(min(frames)).read_bytes())[bay - 1]
    routes = review(game, follow_respawns=True, winning_landing=(tick, left, right))["crossings"]
    matches = [r for r in routes if r["new_frog"] is None and r["confirmed"] == tick / 20]
    result = {"bay": bay, "occupied_frame": tick, "seconds": tick / 20, "jpeg": frames[tick],
              "win_text_confirmed": True, "letter_overlap": similarities, "path_confirmed": bool(matches)}
    if matches:
        (route,) = matches
        path = route["trajectory"]
        result.update(start_frame=path[0]["frame"], finish_frame=path[-1]["frame"],
                      continuous_frames=len(path), visited_rows=sorted({p["row"] for p in path if p["row"] is not None}),
                      landing_seconds=route["landing"])
    return result
