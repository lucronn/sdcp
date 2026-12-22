"""Time the same visible junction after a shared route in two original maze games."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
from PIL import Image

from distant_step import journal
from survey_review import command, photo


def arrivals(game, route):
    _, turns, _, frames = journal(game)
    by_frame = {t["frame"]: i for i, t in enumerate(turns)}
    previous_point = (0,0)
    for stop in route["positions"]:
        tick = round(stop["seconds"]*20)
        assert frames[tick] == stop["picture"]
        i = by_frame[tick]-1
        while i >= 0 and turns[i]["tool"] == "skip":
            i -= 1
        move = command(turns[i]) if i >= 0 else None
        receipt = turns[i+1]["previous"] if move else {}
        if not move or move[0] != "w" or receipt.get("ok") is not True or receipt.get("replaced"):
            raise ValueError(f"Missing accepted walk before frame {tick} in {game.name}")
        with photo(game, frames[tick]) as image:
            # Exclude the entire clock and the HTML surrounding the playable camera.
            patch = np.asarray(image.crop((206, 185, 794, 674)).resize((150,125), Image.Resampling.BOX),
                               dtype=np.int16)
        point = stop["local_position"]
        incoming = point[0]-previous_point[0], point[1]-previous_point[1]
        assert incoming in ((0,1),(1,0),(0,-1),(-1,0))
        previous_point = point
        yield stop, incoming, patch, {"start_seconds":turns[i]["seconds"],"frames":move[1],"receipt_frame":receipt["run_frame"]}


def compare_arrivals(earlier, revised, before_route, after_route):
    one, two = arrivals(earlier, before_route), arrivals(revised, after_route)
    root_a = json.loads((earlier/"practice.json").read_bytes())
    root_b = json.loads((revised/"practice.json").read_bytes())
    assert root_a["seed"] == root_b["seed"]
    matched, common, different = [], 0, None
    for (a, incoming_a, first, aw), (b, incoming_b, second, bw) in zip(one,two):
        if (a["local_position"],incoming_a) != (b["local_position"],incoming_b):
            different = {"earlier":a,"revised":b}
            break
        common += 1
        errors = np.abs(first-second)
        contrast = min(np.ptp(first.mean(axis=2)),np.ptp(second.mean(axis=2)))
        if contrast < 35 or errors.mean() > 1.2 or np.percentile(errors,95) > 6:
            continue
        matched.append({"step":common,"local_position":a["local_position"],"incoming_direction":list(incoming_a),
                        "earlier_seconds":a["seconds"],"revised_seconds":b["seconds"],
                        "seconds_saved":round(a["seconds"]-b["seconds"],3),"earlier_jpeg":a["picture"],
                        "revised_jpeg":b["picture"],"earlier_walk":aw,"revised_walk":bw,
                        "mean_pixel_error":float(errors.mean()),"p95_pixel_error":float(np.percentile(errors,95))})
    return {"seed":root_a["seed"],"shared_ordered_steps":common,"matched_pictures":matched,"first_different_route":different}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("earlier","revised","before_route","after_route"):
        cli.add_argument(field,type=Path)
    args=cli.parse_args()
    print(json.dumps(compare_arrivals(args.earlier,args.revised,json.loads(args.before_route.read_bytes()),
                                     json.loads(args.after_route.read_bytes())),indent=2))
