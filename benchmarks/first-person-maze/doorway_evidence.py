"""Measure a wall at the side of a doorway from the delivered 600-pixel game view."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from compare_openings import compare as compare_openings
from distant_step import compare, journal
from survey_review import command, photo
from survey_route import trace


def measure(game, image):
    with photo(game, image) as frame:
        if frame.size != (1000, 760):
            raise ValueError(f"Unexpected camera size {frame.size}")
        field = np.asarray(frame.crop((200, 380, 800, 680)), dtype=np.int16)
    floor = (abs(field[1:] - 220) <= 17).all(axis=2)
    wall = np.where(floor.any(axis=0), 1 + floor.argmax(axis=0), 300)
    # A run of pixels containing both the center ray and floor below the end wall.
    clear = wall < 300 / 1.4
    left = right = 300
    if clear[300]:
        while left > 0 and clear[left - 1]:
            left -= 1
        while right < 600 and clear[right]:
            right += 1
    return {"jpeg": image, "clear_span": [left, right], "center_wall_px": wall[298:303].tolist(),
            "center_color": np.median(field[0, 298:303], axis=0).astype(int).tolist()}


def progress(route):
    known = {(0, 0)}
    last_new = None
    for step in route["positions"]:
        position = tuple(step["local_position"])
        if position not in known:
            known.add(position)
            last_new = step["seconds"]
    assert len(known) == route["distinct_estimated_positions"]
    return {"walks": route["accepted_forward_intervals"], "estimated_locations": len(known),
            "last_new_location_seconds": last_new}


def closures(source, notebook, game):
    closed = []
    route = trace(source.resolve(), notebook.resolve(), game, closed_views=closed)
    examples = []
    for row in closed:
        picture = measure(game, row["image"])
        left, right = picture["clear_span"]
        if (right - left >= 150 and left <= 300 < right
                and (left > 255 or right < 345)):
            examples.append({**row, "picture": picture})
    visits = [tuple(row["local_position"]) for row in route["positions"]]
    edges = Counter(tuple(sorted((a, b))) for a, b in zip([(0, 0)] + visits, visits))
    return {"camera_notebook": route["notebook"], "matching_controls": route["matching_decisions"],
            "progress": progress(route), "closed_directions": len(closed),
            "last_closure_seconds": max((r["seconds"] for r in closed), default=None),
            "distinct_edges_walked": len(edges), "least_visits_to_walked_edge": min(edges.values(), default=0),
            "pictured_openings_at_closed_directions": examples}


def opening_pair(game, examples, path):
    canvas = Image.new("RGB", (1080, 666), "#13252b")
    draw = ImageDraw.Draw(canvas)
    font = Path(__file__).resolve().parents[2] / "site/fonts/dm-sans.ttf"
    title, label = [ImageFont.truetype(str(font), size) for size in (33,24)]
    draw.text((28,14), "Two passages the notebook marked closed", font=title, fill="white")
    for x, row in zip((28,551), examples[:2], strict=True):
        left, right = row["picture"]["clear_span"]
        draw.text((x,65),f"Camera at {row['seconds']:.1f} s",font=label,fill="#dbe6e8")
        with photo(game,row["image"]) as original:
            game_view = original.crop((200,80,800,680)).resize((500,500),Image.Resampling.LANCZOS)
            canvas.paste(game_view,(x,105))
        side = "left" if (300 - left) > (right - 300) else "right"
        draw.text((x,620),f"Open floor extends to the {side}",font=label,fill="#b1ead2")
    canvas.save(path)


def trials(game):
    packets, turns, _, frames = journal(game)
    actions = [(i, command(t)) for i, t in enumerate(turns) if command(t) is not None]
    results = []
    for n, (i, movement) in enumerate(actions):
        key, held_frames = movement
        if key not in ("a", "d"):
            continue
        turn = turns[i]
        start = turn["frame"]
        stop = actions[n + 1][0] if n + 1 < len(actions) else len(turns) - 1
        end = turns[stop]
        before, after = measure(game, frames[start]), measure(game, frames[end["frame"]])
        side = 1 if key == "a" else 0
        gain = (after["clear_span"][side] - before["clear_span"][side]) * (1 if key == "a" else -1)
        shift_ack = turns[i + 1]["previous"] if i + 1 < len(turns) else {}
        released = not packets[stop]["held"]["keys"]
        same_face = (max(abs(a-b) for a,b in zip(before["center_wall_px"],after["center_wall_px"])) <= 17
                     and max(abs(a-b) for a,b in zip(before["center_color"],after["center_color"])) <= 20)
        cleared = (gain >= 30 and after["clear_span"][0] <= 255 and after["clear_span"][1] >= 345
                   and same_face and released and shift_ack.get("ok") is True and not shift_ack.get("dropped"))
        row = {"seconds":turn["seconds"], "key":key, "held_frames":held_frames, "after_seconds":end["seconds"],
               "before":before, "after":after, "clipped_edge_shift_px":gain, "same_center_face":same_face,
               "acknowledgment":shift_ack, "released":released, "clearance_verified":bool(cleared),
               "next_control":command(end), "forward_after_clearance":False}
        if cleared and command(end) and command(end)[0] == "w" and n + 2 < len(actions):
            following_index = actions[n + 2][0]
            following = turns[following_index]
            forward_ack = turns[stop + 1]["previous"]
            later = measure(game, frames[following["frame"]])
            growth = min(a-b for a,b in zip(later["center_wall_px"],after["center_wall_px"]))
            consistent_color = max(abs(a-b) for a,b in zip(later["center_color"],after["center_color"])) <= 20
            row.update(forward_seconds=following["seconds"], forward_camera=later, min_center_growth_px=growth,
                       forward_after_clearance=bool(growth >= 2 and consistent_color and not packets[following_index]["held"]["keys"]
                                                    and forward_ack.get("ok") and not forward_ack.get("dropped")))
        results.append(row)
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="mode", required=True)
    original = sub.add_parser("closures", help="Replay the recorded participant to locate original closures")
    for arg in ("source", "notebook", "game"):
        original.add_argument(arg, type=Path)
    original.add_argument("--preview", type=Path)
    run = sub.add_parser("trial", help="Compare two original cameras and inspect every delivered sideways move")
    for arg in ("baseline", "game"):
        run.add_argument(arg, type=Path)
    args = cli.parse_args()
    if args.mode == "closures":
        result = closures(args.source, args.notebook, args.game)
        if args.preview:
            opening_pair(args.game, result["pictured_openings_at_closed_directions"], args.preview)
    else:
        result = {"opening":compare_openings(args.baseline,args.game), "clock_comparison":compare(args.baseline,args.game),
                  "sideways_moves":trials(args.game)}
    print(json.dumps(result, indent=2))
