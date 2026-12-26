"""Render the original staircase, the measured route and both notebooks' actual four-minute runs."""

from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image, ImageDraw
from floor_six import landing
from memory import HERE, TEN

film = run_path(str(TEN / "film.py"))
scene, panel, view, sampled, font = (
    film[k] for k in ("scene", "panel", "view", "sampled", "font")
)
from audit import ledger

PREV, TRIAL = "#a9c7ff", "#84e0ae"
FPS = 10


def crop(shot, route, cells_done=0):
    board, raw, _ = shot
    with Image.open(BytesIO(raw)) as original:
        w, h = original.size
        tile = min(h / 22, w / 30)
        ax, ay = (w - 30 * tile) / 2, (h - 20 * tile) / 2
        xs, ys = zip(*((v % 30 + 0.5, v // 30 + 0.5) for v in route))
        left = max(0, min(18, (min(xs) + max(xs)) / 2 - 6))
        top = max(0, min(12.8, (min(ys) + max(ys)) / 2 - 3.6))
        box = (
            round(ax + left * tile),
            round(ay + top * tile),
            round(ax + (left + 12) * tile),
            round(ay + (top + 7.2) * tile),
        )
        image = original.crop(box).resize((555, 333), Image.Resampling.NEAREST)
    points = [
        (round((x - left) * 555 / 12), round((y - top) * 333 / 7.2))
        for x, y in zip(xs, ys)
    ]
    draw = ImageDraw.Draw(image)
    if cells_done:
        trace = points[: cells_done + 1]
        draw.line(trace, fill=TRIAL, width=3)
        for x, y in trace[1:-1]:
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=TRIAL)
    for target, color in ((points[0], "#ffe367"), (points[-1], "#fff0ce")):
        x, y = target
        draw.rounded_rectangle(
            (x - 20, y - 20, x + 20, y + 20), radius=5, outline=color, width=2
        )
    return image


def scene_pair(title, subtitle, footer, sides):
    image, draw = scene(title, subtitle)
    for index, (name, color, picture, detail, result) in enumerate(sides):
        panel(image, draw, index, name, color, picture, detail, result)
    draw.text((47, 675), footer, font=font(22), fill=film["DIM"])
    return image


def player_view(jpeg, row):
    tiles = row.get("maze_tiles")
    if not tiles:
        from agent import dungeon_scene

        measured, _ = dungeon_scene(jpeg)
        if measured.count("@") == measured.count(">") == 1:
            tiles = "".join(measured)
    return view(jpeg, tiles)


def historical(camera):
    receipt, shots = landing(camera)
    (event,) = json.loads((HERE / "original-trial.json").read_bytes())["empty_ascents"]
    before, after = shots[event["before"][0]["frame"]], shots[event["arrival"]["frame"]]
    steps = receipt["first_contacts"]["blocked"][0]["path"]
    start = [before[0].index("@"), before[0].index(">")]
    old = crop(before, start)

    def card(draw_steps, plan):
        return scene_pair(
            "The stairs cost the last battery point",
            "October 18 maze    ·    Original practice pictures, 0.4 seconds apart",
            "Boxes mark the robot and its destination. The line traces a route measured on two pictures."
            if plan
            else "The robot is the yellow square. One step left took it upstairs and ended the attempt.",
            [
                (
                    "Before the move",
                    PREV,
                    old,
                    "Floor 5    ·    7 nutrients    ·    35 points",
                    "1 battery point",
                ),
                (
                    "After the move",
                    TRIAL,
                    crop(after, steps, draw_steps),
                    "Floor 6    ·    7 nutrients    ·    42 points",
                    "9 steps to a battery" if plan else "0 battery points",
                ),
            ],
        )

    yield card(0, False), 38
    for i in range(1, len(steps)):
        yield card(i, True), 2
    yield card(9, True), 28
    released = json.loads((HERE / "original-released.json").read_bytes())[
        "empty_ascents"
    ][0]
    source_floor = before[2]["floor"]
    assert all(t["floor"] != source_floor for t in released["next"]["reserves"])
    (target,) = (
        t["charge"] for t in event["next"]["reserves"] if t["floor"] == source_floor
    )
    yield (
        scene_pair(
            "What carries over to the next attempt?",
            "Same last two game pictures    ·    Same 599 replies on the original recording",
            "On a return visit, the revised notebook can plan how much charge to leave the room with.",
            [
                (
                    "Selected notebook",
                    PREV,
                    crop(after, steps),
                    "Floor 5 exit after this failure",
                    "No charge target",
                ),
                (
                    "Revised notebook",
                    TRIAL,
                    crop(after, steps, 9),
                    "Floor 5 exit after this failure",
                    f"Target of {target} battery points",
                ),
            ],
        ),
        38,
    )


def playbacks(records, results, extended_records=None):
    sides = (
        ("parent", "Selected notebook", PREV),
        ("trial", "Revised notebook", TRIAL),
    )
    diag = results["pairs"]["diagnostic"]
    change = diag["first_different_action"]
    if change is not None:
        target = change["frame"]
        samples = []
        for role, _, _ in sides:
            folder = records / "diagnostic" / role
            wanted = set(range(max(4, target - 8), min(4800, target + 44), 4))
            samples.append(list(sampled(folder, ledger(folder), wanted)))
        for a, b in zip(*samples, strict=True):
            assert a[0]["frame"] == b[0]["frame"]
            panels = []
            for (_, label, col), (row, jpeg, peak) in zip(sides, (a, b), strict=True):
                hud = row.get("hud") or {}
                key = (row["key"] or "wait").replace("Arrow", "")
                panels.append(
                    (
                        label,
                        col,
                        player_view(jpeg, row),
                        f"Floor {hud.get('floor', '?')}    ·    {hud.get('battery', '?')} battery",
                        key.capitalize(),
                    )
                )
            yield (
                scene_pair(
                    "The first different decision",
                    f"October 18 maze    ·    Four-minute runs    ·    {a[0]['seconds']:.1f} seconds elapsed",
                    "Each panel shows what that notebook saw and the input it actually sent.",
                    panels,
                ),
                (27 if a[0]["frame"] == target else 4),
            )
    matches = []
    for role, _, _ in sides:
        entries = diag["players"][role]["returns_to_previously_empty_floor"]
        matches.append({(e["attempt"], e["hud"]["floor"]): e for e in entries})
    common = sorted(
        k for k in matches[0].keys() & matches[1].keys() if k[0] is not None
    )
    if common:
        attempt, floor = common[0]
        panels = []
        for (role, label, color), locations in zip(sides, matches, strict=True):
            entry = locations[(attempt, floor)]
            folder = records / "diagnostic" / role
            row, jpeg, _ = next(sampled(folder, ledger(folder), {entry["frame"]}))
            assert row["image_sha256"] == entry["jpeg"]
            hud = entry["hud"]
            panels.append(
                (
                    label,
                    color,
                    player_view(jpeg, row),
                    f"{entry['seconds']:.1f} seconds    ·    {hud['nutrients']} nutrients",
                    f"{hud['battery']} battery points",
                )
            )
        yield (
            scene_pair(
                f"Back on floor {floor}",
                f"Attempt {attempt}    ·    The first picture of that floor from each run",
                "Each panel shows the moment its player entered the room.",
                panels,
            ),
            38,
        )
    trial = diag["players"]["trial"]
    later = trial["pictured_peak"]
    proof = diag.get("released_on_trial_camera", {}).get("first_difference")
    if (
        proof
        and proof["after_empty_ascent_on_previous_attempt"]
        and proof["frame"] < later["frame"]
    ):
        start = next(
            a["opening_frame"]
            for a in trial["attempt_peaks"]
            if a["attempt"] == proof["attempt"]
        )
        last = later["frame"]
        wanted = set(range(start, last, 24)) | {last}
        cameras = []
        for role, _, _ in sides:
            folder = records / "diagnostic" / role
            cameras.append(sampled(folder, ledger(folder), wanted))
        for old, new in zip(*cameras, strict=True):
            frame = old[0]["frame"]
            assert frame == new[0]["frame"]
            panels = []
            for (role, label, color), (row, jpeg, best) in zip(
                sides, (old, new), strict=True
            ):
                attempt = max(
                    (
                        a["attempt"]
                        for a in diag["players"][role]["attempt_peaks"]
                        if a["opening_frame"] is not None
                        and a["opening_frame"] <= frame
                    ),
                    default=1,
                )
                hud = row.get("hud") or {}
                detail = (
                    f"Attempt {attempt}    ·    Floor {hud['floor']}    ·    {hud['battery']} battery"
                    if hud
                    else f"After attempt {attempt}"
                )
                panels.append(
                    (
                        label,
                        color,
                        player_view(jpeg, row),
                        detail,
                        f"Best  {best}",
                    )
                )
            yield (
                scene_pair(
                    "On the next attempts",
                    f"Same October board    ·    {old[0]['seconds']:.1f} of 240 game seconds",
                    "12× speed. Both cameras follow the players at the same game time.",
                    panels,
                ),
                (22 if frame == last else 1),
            )
    additional = (
        json.loads((HERE / "extended/results.json").read_bytes())
        if extended_records
        else {}
    )
    for case, title in (
        ("diagnostic", "October 18"),
        ("fresh12", "November 12"),
        ("fresh13", "November 13"),
    ):
        original = results["pairs"][case]
        pair = original
        source = records / case
        if extended_records and case != "diagnostic":
            new_case = {"fresh12": "extended12", "fresh13": "extended13"}[case]
            source = extended_records / new_case
            pair = additional["pairs"][new_case]
        panels = []
        for role, label, color in sides:
            folder = source / role
            audit = json.loads((folder / "audit.json").read_bytes())
            peak = audit["pictured_peak"]
            raw = (folder / audit["peak_image"]).read_bytes()
            row = next(r for r in ledger(folder) if r["frame"] == peak["frame"])
            panels.append(
                (
                    label,
                    color,
                    player_view(raw, row),
                    f"Floor {peak['floor']}    ·    {peak['nutrients']} nutrients    ·    {peak['seconds']:.1f} s",
                    f"{peak['score']:,} points",
                )
            )
        common = pair["matching_frames"]
        scope = "Original maze" if case == "diagnostic" else "Fresh maze"
        if common["same_reply"] == common["shared_frames"] and pair["eligible"]:
            note = f"{scope}. All {common['shared_frames']:,} inputs matched."
        else:
            difference = pair["first_different_action"]
            note = (
                f"{scope}. First different input at {difference['seconds']:.1f} seconds."
                if difference
                else f"{scope}. {common['shared_frames']:,} shared decision frames."
            )
        subtitle = (
            "Highest score visible on each player's screen during its four-minute game"
        )
        if pair is not original and pair["eligible"]:
            subtitle = (
                "Complete four-minute games    ·    Same notebooks, dates and renderer"
            )
            note = (
                f"All {common['shared_frames']:,} inputs and pictures matched."
                if common["same_reply"]
                == common["same_jpeg"]
                == common["shared_frames"]
                else note
            )
            note += " The original pair stopped at the shorter wall allowance."
        if not pair["eligible"]:
            selected, revised = (
                pair["players"][r]["game_s"] for r in ("parent", "trial")
            )
            subtitle = f"First runs stopped after {selected:g} and {revised:g} of 240 game seconds"
            note = "The organizer's wall allowance ran out. These are the highest scores observed before it stopped."
        yield (
            scene_pair(
                title + " practice scores",
                subtitle,
                note,
                panels,
            ),
            31,
        )


def render(camera, records, results, dest, *, extended_records=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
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
        str(FPS),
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
        str(dest),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        import itertools

        for image, count in itertools.chain(
            historical(camera), playbacks(records, results, extended_records)
        ):
            data = image.tobytes()
            for _ in range(count):
                encoder.stdin.write(data)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("camera", "records", "package", "kit", "output"):
        cli.add_argument(key, type=Path)
    cli.add_argument(
        "--extended-records", type=Path, help="Include the completed November clocks"
    )
    args = cli.parse_args()
    sys.path[:0] = [str(args.package.resolve() / "installed"), str(args.kit.resolve())]
    render(
        args.camera,
        args.records,
        json.loads((HERE / "results.json").read_bytes()),
        args.output,
        extended_records=args.extended_records,
    )
