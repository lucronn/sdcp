"""Compare the April 8 flower approach on two verified four-minute cameras."""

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
DISTANCE = "9fbd0bedad0e72d3697786ac61a25f72bc51934badb929a28bfbeb3b2692e249"
PARENT = "f7baaee94344418621f76defae159876c75f03234fb5fad3b981a8e9e7b7a2a2"
SIDES = (("parent", 48, "#ffcf91"), ("trial", 1092, "#91e0cc"))


def recording(path, pin, prior, inspect, accepted):
    practice, rows, proof = inspect(path, 240, pin, accepted, archived=False)
    assert practice["game"] == "blarglike" and practice["practice_date"] == "2032-04-08"
    assert practice["agent_errors"] == 0 and all(row["params"].get("key") == row["key"] for row in rows)
    stream = path / "decisions.zst"
    assert json.loads((path / "camera.json").read_bytes()) == dict(
        decisions=len(rows), jpeg_bytes=practice["frame_hashes"]["jpeg_bytes"],
        stream_bytes=stream.stat().st_size,
    )
    proof["notebook"] = pin
    for name in ("camera.json", "decisions.zst"):
        proof["files"][name] = prior.digest(path / name)
    return practice, rows, proof


def first_catch(prior, distance, practice, rows, index, count):
    start = rows[index]
    hud = start["hud"]
    origin = start["maze_tiles"].index("@")
    # A catch on a later floor or after a restart cannot pay for this crossing.
    end = next((a["first_observed_frame"] for a in practice["maze_attempts"]
                if a["first_observed_frame"] > start["frame"]), 4800)
    for i in range(index + 1, count):
        row = rows[i]
        if row["frame"] >= end or (row.get("hud") and row["hud"]["floor"] != hud["floor"]):
            break
        if not row.get("hud") or row["hud"]["nutrients"] == hud["nutrients"]:
            continue
        assert row["hud"]["nutrients"] == hud["nutrients"] + 1
        previous = rows[i - 1]
        cells = row["maze_tiles"]
        player = cells.index("@")
        gain = row["hud"]["battery"] - previous["hud"]["battery"]
        assert gain == 10 and previous["maze_tiles"].index("@") == player
        return dict(prior.point(row), player=player, gain=gain, steps_to_stairs=distance(cells),
                    in_corridor=player // 30 == origin // 30 and player >= origin)
    return None


def draw(font, result, start, views):
    ink, muted, rule = "#f6f7f6", "#bfccd6", "#43505d"
    canvas = Image.new("RGB", (2136, 1240), "#121d28")
    pen = ImageDraw.Draw(canvas)

    def label(x, y, text, size, width, color=ink, right=False):
        face = ImageFont.truetype(str(font), size)
        if face.getlength(text) > width:
            raise ValueError(f"Label too wide: {text}")
        pen.text((x, y), text, font=face, fill=color, anchor="rt" if right else "lt")

    first = result["first_difference"]
    label(48, 35, "SDCP     /     BLARGLIKE     /     APRIL 8", 34, 900, muted)
    clock = f'Attempt 1     /     Floor 6     /     Frame {first["frame"]}     /     {first["seconds"]:.1f} s'
    label(2088, 35, clock, 34, 1080, muted, True)
    label(45, 101, "A flower on the way to the stairs", 72, 2040)
    caption = (f'The player needed {result["steps_to_stairs"]} moves and had {first["hud"]["battery"]} units of charge. '
               f'A flower {result["steps_to_flower"]} squares to the right offered 10 more.')
    label(48, 204, caption, 38, 2040, muted)
    strip = start.crop(result["corridor_crop"]).resize((2040, 200), Image.Resampling.NEAREST)
    canvas.paste(strip, (48, 271))
    for role, x, color in SIDES:
        track = result[role]
        direction = track["request"]["params"]["key"].removeprefix("Arrow")
        label(x, 509, track["label"], 45, 400, color)
        delay = (track["shown"]["frame"] - first["frame"]) / 20
        label(x + 996, 515, f"{direction} arrow     /     {delay:.1f} s later",
              36, 545, ink, True)
        canvas.paste(views[role].crop(result["board_crop"]), (x, 582))

    gap = result["first_gap"]
    window = f"Peak to {gap / 20:.1f} s" if gap else "4-min peak"
    columns = ((48, "Attempt 1"), (854, "First catch on floor 6"), (1194, "Charge at catch"),
               (1492, "Steps to stairs"), (1795, "Floor 7 entry"), (2088, window))
    for x, title in columns:
        label(x, 982, title, 32, 425, muted, x != 48)
    for i, (role, _, color) in enumerate(SIDES):
        track = result[role]
        catch, entry = track["catch"], track["arrival"]
        y = 1056 + 86 * i
        pen.line((48, y - 23, 2088, y - 23), rule, 2)
        label(48, y, track["label"], 40, 330, color)
        caught = "Unseen"
        if catch:
            where = "In corridor" if catch["in_corridor"] else "Off corridor"
            caught = f'{where} at {catch["seconds"]:.1f} s'
        label(854, y, caught, 40, 475, ink, True)
        label(1194, y, str(catch["hud"]["battery"]) if catch else "—", 41, 285, ink, True)
        label(1492, y, str(catch["steps_to_stairs"]) if catch else "—", 41, 245, ink, True)
        label(1795, y, f'{entry["seconds"]:.1f} s' if entry else "Unseen", 41, 260, color, True)
        label(2088, y, str(track["peak"]["hud"]["score"]), 44, 235, color, True)
    return canvas


def make(bench, parent, trial, output, pin):
    helper = bench / "maze-retry-charge/picture.py"
    assert sha256(helper.read_bytes()).hexdigest() == PICTURE
    prior = SimpleNamespace(**run_path(str(helper)))
    cameras = bench / "maze-flower-approach/shared-arrow/ten-minutes"
    audit = bench / "maze-return-stairs/audit.py"
    scorer = bench / "round-entry/stock-flight/score.py"
    shortfall = bench / "maze-wall-waits/shortfall.py"
    font = bench.parent / "site/fonts/dm-sans-bold.ttf"
    assert prior.digest(cameras / "camera_stream.py") == prior.CAMERA
    assert prior.digest(cameras / "camera_seek.py") == prior.SEEK
    assert prior.digest(audit) == prior.AUDIT and prior.digest(scorer) == prior.SCORE
    assert prior.digest(font) == prior.FONT and prior.digest(shortfall) == DISTANCE
    sys.path.insert(0, str(cameras))
    from camera_stream import frame_at

    distance = run_path(str(shortfall))["distance"]
    inspect, accepted = run_path(str(audit))["inspect_rows"], run_path(str(scorer))["accepted"]
    before, old, left = recording(parent, PARENT, prior, inspect, accepted)
    after, new, right = recording(trial, pin, prior, inspect, accepted)
    for key in ("practice_seed_salt", "seed", "opening_layout"):
        assert before[key] == after[key], key
    gap = min(left["missing_frames"] + right["missing_frames"], default=None)
    count = (gap or 4800) // 4 - 1
    index = prior.divergence(old, new, count)
    choice = old[index]
    assert choice["frame"] == 820 and (choice["key"], new[index]["key"]) == ("ArrowLeft", "ArrowRight")
    cells = choice["maze_tiles"]
    assert cells == new[index]["maze_tiles"] and choice["hud"] == new[index]["hud"]
    origin = cells.index("@")
    flower = cells.index("f", origin, (origin // 30 + 1) * 30)
    assert cells[origin + 1:flower] == "." * (flower - origin - 1)
    # Receipts can precede movement. Find the first synchronized positions in the pictures.
    shown = next((i for i in range(index + 1, count)
                  if old[i]["image_sha256"] != new[i]["image_sha256"]), None)
    if shown is None or old[shown]["maze_tiles"][origin - 1] != "@" or new[shown]["maze_tiles"][origin + 1] != "@":
        raise ValueError("The first different pictures do not show the opposing steps")
    _, raw = frame_at(parent / "decisions.zst", old, choice["frame"])
    with Image.open(BytesIO(raw)) as picture:
        assert picture.size == (1600, 1000)
        start = picture.convert("RGB")
    views = {}
    for role, label, run, practice, rows, proof in (
        ("parent", "Revision 64", parent, before, old, left),
        ("trial", "Revision 65", trial, after, new, right),
    ):
        assert choice["hud"]["floor"] == 6
        assert sum(a["first_observed_frame"] <= choice["frame"] for a in practice["maze_attempts"]) == 1
        views[role], _ = prior.measure(run, practice, rows, proof, index, shown, count)
        proof.update(label=label, position_after=rows[shown]["maze_tiles"].index("@"),
                     catch=first_catch(prior, distance, practice, rows, index, count))
    result = dict(parent=left, trial=right, day=before["practice_date"], first_difference=prior.point(choice),
                  equal_requests=index, first_gap=gap, uninterrupted_decisions=count,
                  position_before=origin, flower=flower, steps_to_flower=flower - origin,
                  stairs=cells.index(">"), steps_to_stairs=distance(cells),
                  corridor_crop=(264, 700, 1284, 800), board_crop=(276, 480, 1272, 840))
    canvas = draw(font, result, start, views)
    with output.open("xb") as handle:
        canvas.save(handle, "PNG", optimize=True)
    return dict(result, size=canvas.size, sha256=prior.digest(output), bytes=output.stat().st_size)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for arg in ("bench", "parent", "trial", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--pin", required=True, help="Expected revision 65 notebook SHA-256")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(make(**vars(cli.parse_args())), indent=2, allow_nan=False))
