"""Show the original landing and side-by-side pictures from both new organizer games."""

import argparse
import subprocess
import sys
from io import BytesIO
from pathlib import Path

from experiment import DATES, HERE
from PIL import Image

FULL = HERE.parent / "ten-minutes"
sys.path.insert(0, str(FULL))
from audit import ledger, read
from camera_stream import frames
from film import DIM, font, panel, sampled, scene, stamp, view

ROLES = (("parent", "Previous release", "#a9c7ff"), ("trial", "Revised player", "#84e0ae"))


def distant_view(jpeg, cell):
    with Image.open(BytesIO(jpeg)) as im:
        w, h = im.size
        t = min(h / 22, w / 30)
        bx, by = (w - 30 * t) / 2, (h - 20 * t) / 2
        y, x = divmod(cell, 30)
        left, top = min(max(x - 2, 0), 25), min(max(y - 1, 0), 17)
        box = tuple(round(v) for v in (bx + left * t, by + top * t, bx + (left + 5) * t, by + (top + 3) * t))
        return im.crop(box).resize((555, 333), Image.Resampling.NEAREST)


def landing_clips(original):
    exceptions = read(FULL / "results.json")["abandoned_landings"]
    old, new = (read(HERE / ("probe-" + role + ".json")) for role, _, _ in ROLES)
    needed = {e[k] for e in exceptions for k in ("start", "middle_seen", "closed")}
    shots = {
        r["frame"]: (r, jpeg)
        for r, jpeg in frames(original / "decisions.zst", ledger(original))
        if r["frame"] in needed
    }
    for case in exceptions:
        start = case["start"]
        prior, revised = (next(x for x in result["outcomes"] if x["start"] == start) for result in (old, new))
        assert not prior["accepted"] and revised["accepted"]
        (tile,) = case["changed_terrain"]
        for label, key, count in (("First arrow", "start", 13), ("Second arrow took effect", "closed", 36)):
            row, jpeg = shots[case[key]]
            hud = row["hud"]
            pickup = case["landing"] == "harvest"
            title = "The player picked up a flower" if pickup else "The player walked one square"
            im, draw = scene(title, "Original October recording  ·  Two crops of the same camera frame")
            panel(
                im,
                draw,
                0,
                "Around the player",
                "#84e0ae",
                view(jpeg, row["maze_tiles"]),
                f"Battery  {hud['battery']}      Nutrients  {hud['nutrients']}",
                stamp(row["seconds"]),
            )
            panel(
                im,
                draw,
                1,
                "Elsewhere in the room",
                "#a9c7ff",
                distant_view(jpeg, tile["tile"]),
                "Pickup message" if pickup and key == "closed" else "Distant tile",
                label,
            )
            caption = (
                "Same landing picture. Previous release waited. Revised player confirmed the move."
                if key == "closed"
                else "Arrows and camera frames come from the original practice run."
            )
            draw.text((47, 675), caption, font=font(23), fill=DIM)
            yield im, count


def decision_clip(folders, rows, report):
    match = next(
        (e for e in report["matched_landings"] if e.get("trial_outcome") in ("harvest", "walk")), None
    )
    difference = report["first_difference"]
    if match:
        starts = [match["parent_close"], match["trial_close"]]
        header = "The next arrow after landing"
    elif difference and difference["identical_picture"] and difference["parent"] != difference["trial"]:
        starts = [difference["frame"], difference["frame"]]
        header = "The first different decision"
    else:
        return
    offsets = (0, 4, 8, 12)
    shots = []
    for (role, _, _), folder, turns, start in zip(ROLES, folders, rows, starts, strict=True):
        wanted = {start + delta for delta in offsets}
        if match and match.get("identical_result_jpeg"):
            wanted.add(match["following"][role]["seen"])
        shots.append({row["frame"] - start: (row, jpeg) for row, jpeg, _ in sampled(folder, turns, wanted)})
    for delta in offsets:
        if not all(delta in side for side in shots):
            continue
        im, draw = scene(header, f"Fresh games  ·  {report['day']}  ·  Aligned at the same camera picture")
        for side, (_, name, color) in enumerate(ROLES):
            row, jpeg = shots[side][delta]
            key = "Wait" if row["tool"] == "skip" else (row["key"] or row["tool"]).removeprefix("Arrow")
            hud = row["hud"]
            panel(
                im,
                draw,
                side,
                name,
                color,
                view(jpeg, row["maze_tiles"]),
                f"Battery  {hud['battery']}      Nutrients  {hud['nutrients']}",
                f"{stamp(row['seconds'])}     {key}",
            )
        saved = match.get("same_move_seconds_saved") if match else None
        caption = (
            f"The next move appeared {saved:.1f} seconds earlier in the revised player's game."
            if saved is not None and saved > 0 and delta == offsets[-1]
            else "Each label shows the action actually issued on that picture."
        )
        draw.text((47, 675), caption, font=font(23), fill=DIM)
        yield im, 15
    if match and match.get("identical_result_jpeg") and match["same_move_seconds_saved"] > 0:
        saved = match["same_move_seconds_saved"]
        im, draw = scene("The same move appeared sooner", f"Identical original JPEGs  ·  {report['day']}")
        for side, (role, name, color) in enumerate(ROLES):
            move = match["following"][role]
            row, jpeg = shots[side][move["seen"] - starts[side]]
            panel(
                im,
                draw,
                side,
                name,
                color,
                view(jpeg, row["maze_tiles"]),
                f"Game clock  {stamp(row['seconds'])}     {move['key'].removeprefix('Arrow')}",
                f"{move['seconds_from_landing']:.1f} s after landing",
            )
        draw.text(
            (47, 675),
            f"The revised player saw this square {saved:.1f} seconds sooner after the landing.",
            font=font(23),
            fill=DIM,
        )
        yield im, 33


def live_clips(runs, records, results):
    for day, date in DATES.items():
        folders = [runs / (day + "-" + role) for role, _, _ in ROLES]
        rows = [ledger(folder) for folder in folders]
        yield from decision_clip(folders, rows, results[day])
        common = sorted({r["frame"] for r in rows[0]} & {r["frame"] for r in rows[1]})
        wanted = set(common[::6])
        for left, right in zip(
            *(sampled(folder, turns, wanted) for folder, turns in zip(folders, rows, strict=True)),
            strict=True,
        ):
            assert left[0]["frame"] == right[0]["frame"]
            im, draw = scene(
                "Two fresh games on the same board",
                f"{date}   ·   {'Development board' if day == 'oct17' else 'Held-out board'}",
            )
            for side, ((_, name, color), (row, raw, peak)) in enumerate(
                zip(ROLES, (left, right), strict=True)
            ):
                hud = row.get("hud")
                line = f"Floor {hud['floor']}  ×  {hud['nutrients']} nutrients" if hud else "Opening screen"
                panel(im, draw, side, name, color, view(raw, row.get("maze_tiles")), line, f"Best  {peak}")
            draw.text(
                (47, 675),
                f"Game clock  {stamp(left[0]['seconds'])}     ·     Synchronized original camera frames",
                font=font(23),
                fill=DIM,
            )
            yield im, 1
        scores = results[day]["peaks"]
        im, draw = scene("Highest scores on this board", f"{date}   ·   Two minutes per notebook")
        for side, (role, name, color) in enumerate(ROLES):
            root = records / (day + "-" + role)
            report = read(root / "audit.json")
            peak = report["pictured_peak"]
            row = next(r for r in rows[side] if r["frame"] == peak["frame"])
            panel(
                im,
                draw,
                side,
                name,
                color,
                view((root / report["peak_image"]).read_bytes(), row["maze_tiles"]),
                f"Floor {peak['floor']}  ×  {peak['nutrients']} nutrients",
                f"{scores[role]} points",
            )
        draw.text(
            (47, 675),
            "Blarglike  ·  Local organizer practice  ·  Scores read from the game display",
            font=font(23),
            fill=DIM,
        )
        yield im, 34


def render(original, runs, records, output):
    output.parent.mkdir(exist_ok=True, parents=True)
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "12",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for clips in (landing_clips(original), live_clips(runs, records, read(HERE / "results.json"))):
            for im, count in clips:
                raw = im.tobytes()
                for _ in range(count):
                    encoder.stdin.write(raw)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the side-by-side replay")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "runs", "records", "output"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    render(args.original, args.runs, args.records, args.output)
