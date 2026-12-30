"""Show the first wall decision on the two verified Blarglike recordings."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont


PICTURE = "2677f7a6a5741b0d1405b5b6f56cb74e3d939a9761503f77def5cdeefee1c387"


def draw(font, result, pictures, sides):
    ink, muted, rule = "#f6f7f6", "#bfccd6", "#43505d"
    canvas = Image.new("RGB", (2136, 1194), "#121d28")
    pen = ImageDraw.Draw(canvas)

    def label(x, y, text, size, width, color=ink, right=False):
        face = ImageFont.truetype(str(font), size)
        if face.getlength(text) > width:
            raise ValueError(f"Label too wide: {text}")
        pen.text((x, y), text, font=face, fill=color, anchor="rt" if right else "lt")

    first = result["first_difference"]
    clock = f'Attempt {result["attempt"]}     /     Frame {first["frame"]:,}     /     {first["seconds"]:.1f} s'
    label(48, 36, "SDCP     /     BLARGLIKE PRACTICE", 34, 910, muted)
    label(2088, 36, clock, 34, 1020, muted, True)
    label(45, 105, "The cost of waiting at a wall", 76, 2040)
    delay = (result["parent"]["shown"]["frame"] - first["frame"]) / 20
    caption = (f"Revision 63 spent one unit of charge without moving. "
               f"The last two pictures show both players {delay:.1f} s later.")
    label(48, 218, caption, 38, 2040, muted)
    pen.line((48, 288, 2088, 288), rule, 3)
    label(48, 321, "Before the move", 44, 410)
    label(696, 326, f'Floor {first["hud"]["floor"]}', 36, 210, muted, True)
    for role, x, color in sides:
        track = result[role]
        key = track["request"]["params"].get("key")
        direction = key.removeprefix("Arrow") + " arrow" if key else "Skip"
        label(x + 696, 321, track["label"], 44, 340, color)
        label(x + 1344, 326, direction, 36, 280, ink, True)

    # Use one crop around the original square for all three views. The battery
    # strips come from those same JPEGs, before either player reaches the stairs.
    for x, image in zip((48, 744, 1440), pictures, strict=True):
        board = image.crop(result["board_crop"]).resize((648, 432), Image.Resampling.NEAREST)
        battery = image.crop(result["battery_crop"]).resize((510, 108), Image.Resampling.NEAREST)
        canvas.paste(board, (x, 392))
        pen.rectangle((x, 824, x + 647, 931), fill="black")
        canvas.paste(battery, (x + 69, 824))

    gap = result["first_gap"]
    window = f"Until gap at {gap / 20:.1f} s" if gap else "Ten-minute runs"
    next_floor = first["hud"]["floor"] + 1
    label(48, 964, window, 32, 405, muted)
    columns = ((852, f"Floor {next_floor} entry"), (1240, "Charge left"),
               (1735, "Nutrients × floor"), (2088, "Best score"))
    for x, title in columns:
        label(x, 964, title, 32, 360, muted, True)
    for i, (role, _, color) in enumerate(sides):
        y = 1035 + i * 81
        pen.line((48, y - 22, 2088, y - 22), rule, 2)
        track = result[role]
        label(48, y, track["label"], 41, 386, color)
        entry = track["arrival"]
        peak = track["peak"]["hud"]
        label(852, y, f'{entry["seconds"]:.1f} s' if entry else "Unseen", 42, 335, ink, True)
        label(1240, y, str(entry["hud"]["battery"]) if entry else "—", 43, 310, color, True)
        label(1735, y, f'{peak["nutrients"]} × {peak["floor"]}', 42, 410, ink, True)
        label(2088, y, f'{peak["score"]:,}', 44, 300, color, True)
    return canvas


def make(bench, parent, trial, output, pin):
    helper = bench / "maze-retry-charge/picture.py"
    assert sha256(helper.read_bytes()).hexdigest() == PICTURE
    prior = SimpleNamespace(**run_path(str(helper)))
    cameras = bench / "maze-flower-approach/shared-arrow/ten-minutes"
    audit = bench / "maze-return-stairs/audit.py"
    scorer = bench / "round-entry/stock-flight/score.py"
    font = bench.parent / "site/fonts/dm-sans-bold.ttf"
    assert prior.digest(cameras / "camera_stream.py") == prior.CAMERA
    assert prior.digest(cameras / "camera_seek.py") == prior.SEEK
    assert prior.digest(audit) == prior.AUDIT and prior.digest(scorer) == prior.SCORE
    assert prior.digest(font) == prior.FONT
    sys.path.insert(0, str(cameras))
    from camera_stream import frame_at

    inspect, accepted = run_path(str(audit))["inspect_rows"], run_path(str(scorer))["accepted"]
    before, old, left = prior.recording(parent, prior.TRIAL, inspect, accepted)
    after, new, right = prior.recording(trial, pin, inspect, accepted)
    for key in ("practice_date", "practice_seed_salt", "seed", "opening_layout"):
        assert before[key] == after[key], key
    gap = min(left["missing_frames"] + right["missing_frames"], default=None)
    count = (gap or 12000) // 4 - 1
    index = prior.divergence(old, new, count)
    choice = old[index]
    assert choice["frame"] == 9756 and choice["key"] == "ArrowRight"
    cells = choice["maze_tiles"]
    origin = cells.index("@")
    assert cells == new[index]["maze_tiles"] and cells[origin + 1] == "#"
    assert choice["hud"] == new[index]["hud"]
    shown = index + 2
    if shown >= count:
        raise ValueError("The clock stopped before the move became visible")
    left["position_after"] = old[shown]["maze_tiles"].index("@")
    right["position_after"] = new[shown]["maze_tiles"].index("@")
    assert left["position_after"] == origin
    assert old[shown]["hud"] == dict(choice["hud"], battery=choice["hud"]["battery"] - 1)
    assert old[shown]["image_sha256"] != new[shown]["image_sha256"]
    attempt = max(a["ordinal"] for a in before["maze_attempts"] if a["first_observed_frame"] <= choice["frame"])
    _, raw = frame_at(parent / "decisions.zst", old, choice["frame"])
    with Image.open(BytesIO(raw)) as picture:
        assert picture.size == (1600, 1000)
        start = picture.convert("RGB")
    left["label"], right["label"] = "Revision 63", "Revision 64"
    parent_view, _ = prior.measure(parent, before, old, left, index, shown, count)
    trial_view, _ = prior.measure(trial, after, new, right, index, shown, count)
    # Inset the previous 432 by 204 view to enlarge the player and adjacent wall.
    x, y, _, _ = prior.board_crop(origin)
    result = dict(parent=left, trial=right, attempt=attempt, first_difference=prior.point(choice),
                  position_before=origin, equal_requests=index, first_gap=gap, uninterrupted_decisions=count,
                  board_crop=(x + 108, y + 30, x + 324, y + 174), battery_crop=(76, 0, 246, 36))
    canvas = draw(font, result, (start, parent_view, trial_view), prior.SIDES)
    with output.open("xb") as handle:
        canvas.save(handle, "PNG", optimize=True)
    return dict(result, size=canvas.size, sha256=prior.digest(output), bytes=output.stat().st_size)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for arg in ("bench", "parent", "trial", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--pin", required=True, help="Expected revision 64 notebook SHA-256")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(make(**vars(cli.parse_args())), indent=2, allow_nan=False))
