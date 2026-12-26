"""Render the measured first battery decision and four matched practice scores."""

from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw
from outcomes import HERE, TEN_MINUTES, ledger, read
from runpy import run_path

art = run_path(str(TEN_MINUTES / "film.py"))
font, scene, panel, view, sampled, stamp = [
    art[k] for k in ("font", "scene", "panel", "view", "sampled", "stamp")
]
COLORS = ("#a9c7ff", "#84e0ae")
ROLES = ("parent", "trial")
NAMES = ("Previous notebook", "Revised notebook")
FPS = 10


def tile_view(jpeg, cells, origin, battery):
    with Image.open(BytesIO(jpeg)) as im:
        width, height = im.size
        step = min(width / 30, height / 22)
        x0, y0 = (width - 30 * step) / 2, (height - 20 * step) / 2
        ox, oy = origin % 30, origin // 30
        left, top = min(20, max(0, ox - 4.5)), min(14, max(0, oy - 2.5))
        box = tuple(
            round(v)
            for v in (
                x0 + left * step,
                y0 + top * step,
                x0 + (left + 10) * step,
                y0 + (top + 6) * step,
            )
        )
        zoom = im.crop(box).resize((555, 333), Image.Resampling.NEAREST)
    pencil = ImageDraw.Draw(zoom)
    for tile, color, margin in (
        (battery, "#ffb460", 4),
        (cells.index("@"), "#eaf3ff", 9),
    ):
        ax, ay = ((tile % 30) - left) * 55.5, ((tile // 30) - top) * 55.5
        pencil.rounded_rectangle(
            (ax + margin, ay + margin, ax + 55 - margin, ay + 55 - margin),
            4,
            outline=color,
            width=3,
        )
    return zoom


def card(records, prior_folder, results, output):
    pair = results["pairs"]["diagnostic"]
    diff = pair["first_different_action"]
    witness = next(
        e
        for e in pair["changes"]
        if e["status"] == "pictured pickup" and e["picture"]["frame"] == diff["frame"]
    )
    start, landed = diff["frame"], witness["landing"]["frame"]
    camera = {side: ledger(records / "diagnostic" / side) for side in ROLES}
    tail = range(40, 4800, 60)
    wanted = set(range(start, landed + 17, 4)) | set(tail) | {4796}
    shots = {
        side: {
            r["frame"]: (r, j, p)
            for r, j, p in sampled(records / "diagnostic" / side, rows, wanted)
        }
        for side, rows in camera.items()
    }
    origin, target = witness["picture"]["player"], witness["destination"]

    def board(frame, title, sub, footer, *, focus=False, before=False):
        im, draw = scene(title, sub)
        for i, side in enumerate(ROLES):
            row, jpeg, peak = shots[side][frame]
            cells, hud = (
                row.get("maze_tiles") or (row.get("maze_scene") or {}).get("cells"),
                row.get("hud"),
            )
            close = focus and cells and cells.count("@") == 1
            zoom = (
                tile_view(jpeg, cells, origin, target) if close else view(jpeg, cells)
            )
            key = (diff["previous"] if i == 0 else diff["trial"])[1][
                "key"
            ].removeprefix("Arrow")
            line = (
                f"Same picture   ·   Chose {key.lower()}"
                if before
                else (
                    f"Floor {hud['floor']}   ·   {hud['nutrients']} nutrients"
                    if hud
                    else "Between attempts"
                )
            )
            score = (
                f"Charge   {hud['battery']}"
                if hud and focus
                else f"Best   {peak:,} points"
            )
            panel(im, draw, i, NAMES[i], COLORS[i], zoom, line, score)
        draw.text((47, 675), footer, font=font(22), fill=art["DIM"])
        return im.tobytes()

    command = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "19",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:

        def hold(picture, count):
            for _ in range(count):
                enc.stdin.write(picture)

        same = diff["seconds"]
        hold(
            board(
                start,
                "One step from a battery",
                f"November 12 maze   ·   {same:.1f} seconds   ·   Same original picture",
                "White marks the robot. Orange marks the battery.",
                focus=True,
                before=True,
            ),
            35,
        )
        for frame in range(start, landed + 17, 4):
            hold(
                board(
                    frame,
                    "What the next pictures showed",
                    f"Organizer practice   ·   Game clock {stamp(frame / 20)}",
                    "The camera stays over the same squares on both sides.",
                    focus=True,
                ),
                10 if frame == landed else 6,
            )
        hold(
            board(
                landed,
                "The pickup registered",
                f"Floor {witness['landing']['hud']['floor']}   ·   After the two different arrows",
                f"Revised player’s charge rose from {witness['picture']['hud']['battery']} to {witness['landing']['hud']['battery']}.",
                focus=True,
            ),
            25,
        )
        for frame in [*tail, 4796]:
            hold(
                board(
                    frame,
                    "The full four-minute run",
                    f"Same dated maze   ·   Game clock {stamp(frame / 20)}",
                    "30× game time   ·   Camera crops follow the players.",
                ),
                1,
            )
        prior = read(HERE / "prior/results.json")
        first = prior["first_different_action"]
        event = next(
            e
            for e in prior["changes"]
            if e["picture"]["frame"] == first["frame"]
            and e["status"] == "pictured pickup"
        )
        im, draw = scene(
            "A battery the player could afford to pass",
            "November 13   ·   The next pictures after the two different arrows",
        )
        for i, role in enumerate(ROLES):
            folder = prior_folder / role
            row, jpeg, _ = next(
                sampled(folder, ledger(folder), {event["landing"]["frame"]})
            )
            cells = row.get("maze_tiles") or row["maze_scene"]["cells"]
            zoom = tile_view(
                jpeg, cells, event["picture"]["player"], event["destination"]
            )
            arrow = (
                first["previous" if i == 0 else "trial"][1]["key"]
                .removeprefix("Arrow")
                .lower()
            )
            points = prior["players"][role]["pictured_peak"]["score"]
            panel(
                im,
                draw,
                i,
                NAMES[i],
                COLORS[i],
                zoom,
                f"Moved {arrow}   ·   Charge {row['hud']['battery']}",
                f"Final best   {points:,} points",
            )
        draw.text(
            (47, 675),
            "Both started with 19 charge. Collecting the battery changed the rest of the run.",
            font=font(22),
            fill=art["DIM"],
        )
        hold(im.tobytes(), 45)
        im, draw = scene(
            "Four registered mazes and one extra check",
            "Highest score visible on either player's camera during four minutes",
        )
        xs = (60, 570, 870)
        for x, title in zip(xs, ("Practice maze", "Previous", "Revised")):
            draw.text((x, 174), title, font=font(32, True), fill=art["DIM"])
        for i, (case, title) in enumerate(
            (
                ("diagnostic", "November 12"),
                ("fresh14", "November 14 · fresh"),
                ("fresh15", "November 15 · fresh"),
                ("october", "October 18 · earlier test"),
                ("prior", "November 13 · extra check"),
            )
        ):
            scores = (prior if case == "prior" else results["pairs"][case])["players"]
            parts = [title] + [
                f"{scores[role]['pictured_peak']['score']:,}" for role in ROLES
            ]
            for x, v, c in zip(xs, parts, (art["FG"], *COLORS)):
                draw.text((x, 252 + 80 * i), v, font=font(37, True), fill=c)
        draw.text(
            (60, 675),
            "Blarglike   ·   Native Ubuntu organizer practice",
            font=font(22),
            fill=art["DIM"],
        )
        hold(im.tobytes(), 40)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("prior_records", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    card(
        args.records.resolve(),
        args.prior_records.resolve(),
        read(HERE / "results.json"),
        args.output.resolve(),
    )
