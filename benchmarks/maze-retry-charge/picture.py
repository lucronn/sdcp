"""Show the first different maze requests, next-floor charge and visible peaks."""

from argparse import ArgumentParser
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image, ImageDraw, ImageFont


PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
TRIAL = "85385290b44daa264f3bbf5c042b526a604c251b8ad91b711e3c7b39648789d9"
AUDIT = "6796a02617264d780aafa15ca77ebbbea220904bb62cdcb030e1008ebd24a41c"
SCORE = "ce58dc4ea3bae7d55e840d44ea970c9c3b17efd93043bb3b3c8825ad4af77b24"
CAMERA = "2739049ac9aee2d7d5ffe762e9c4733c9ac912af545a11c91fd48a367c7f305b"
SEEK = "a1511d854c0e851190b98600e44213bb09f2cddbe80359b30514dc98234ade9c"
FONT = "2a8e7f713ee79fbccdef3cef5c787aff47580299f7da60144961e7db2ec08211"
SIDES = (("parent", 48, "#ffcf91"), ("trial", 744, "#91e0cc"))


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def recording(path, pin, inspect, accepted):
    notebook = json.loads((path / "practice.json").read_bytes())["notebook_sha256"]
    if pin is not None and notebook != pin:
        raise ValueError(f"Unexpected notebook in {path}")
    practice, rows, proof = inspect(path, 600, notebook, accepted, archived=False)
    assert practice["game"] == "blarglike" and practice["agent_errors"] == 0
    assert practice["notebook_sha256"] == notebook
    assert all(row["params"].get("key") == row["key"] for row in rows)
    stream = path / "decisions.zst"
    assert json.loads((path / "camera.json").read_bytes()) == dict(
        decisions=len(rows), jpeg_bytes=practice["frame_hashes"]["jpeg_bytes"],
        stream_bytes=stream.stat().st_size,
    )
    proof["files"]["camera.json"] = digest(path / "camera.json")
    proof["files"]["decisions.zst"] = digest(stream)
    proof["notebook"] = notebook
    return practice, rows, proof


def divergence(old, new, count):
    for i in range(count):
        a, b = old[i], new[i]
        frame = (i + 1) * 4
        if a["frame"] != frame or b["frame"] != frame:
            raise ValueError(f"Clock mismatch at frame {frame}")
        if a["image_sha256"] != b["image_sha256"]:
            raise ValueError(f"Pictures differ before the first changed reply at frame {frame}")
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            return i
    raise ValueError(f"No different request through frame {count * 4}")


def point(row):
    return dict(frame=row["frame"], seconds=row["seconds"], hud=row["hud"], jpeg=row["image_sha256"])


def measure(run, practice, rows, proof, index, shown, count):
    from camera_stream import frames

    choice = rows[index]
    floor = choice["hud"]["floor"]
    # An entry after the next restart belongs to a different attempt.
    restart = next((attempt["first_observed_frame"] for attempt in practice["maze_attempts"]
                    if attempt["first_observed_frame"] > choice["frame"]), 12000)
    entry = next((r for r in rows[index + 1:count] if r["frame"] < restart
                  and r.get("hud") and r["hud"]["floor"] == floor + 1), None)
    peak = max((r for r in rows[:count] if r.get("hud")), key=lambda r: r["hud"]["score"])
    assert peak["hud"]["score"] == peak["hud"]["nutrients"] * peak["hud"]["floor"]
    if count == len(rows):
        assert practice["practice_score"]["picture"]["sha256"] == peak["image_sha256"]
    proof.update(request=dict(tool=choice["tool"], params=choice["params"]), shown=point(rows[shown]),
                 arrival=point(entry) if entry else None, peak=point(peak))
    # Exhaust the checked stream, retaining only the two displayed JPEGs.
    wanted = {rows[shown]["frame"], peak["frame"]}
    pictures = {}
    for row, jpeg in frames(run / "decisions.zst", rows):
        if row["frame"] in wanted:
            with Image.open(BytesIO(jpeg)) as picture:
                assert picture.size == (1600, 1000)
                pictures[row["frame"]] = picture.convert("RGB")
    return pictures[rows[shown]["frame"]], pictures[peak["frame"]]


def board_crop(player):
    # The 30 by 20 grid is centered between the camera's two status rows.
    row, col = divmod(player, 30)
    tile = 1000 / 22
    x = round(800 + (col - 14.5) * tile)
    y = round((row + 1.5) * tile)
    left, top = max(0, min(x - 216, 1600 - 432)), max(0, min(y - 102, 1000 - 204))
    return left, top, left + 432, top + 204


def draw(font, result, pictures):
    canvas = Image.new("RGB", (1440, 940), "#121d28")
    pen = ImageDraw.Draw(canvas)
    ink, muted, rule = "#f6f7f6", "#bfccd6", "#43505d"

    def label(x, y, text, size, width, color=ink, right=False):
        face = ImageFont.truetype(str(font), size)
        if face.getlength(text) > width:
            raise ValueError(f"Label too wide: {text}")
        pen.text((x, y), text, font=face, fill=color, anchor="rt" if right else "lt")

    first = result["first_difference"]
    hud = first["hud"]
    label(48, 32, "SDCP     /     BLARGLIKE PRACTICE", 25, 570, muted)
    clock = f'Attempt {result["attempt"]}     /     Frame {first["frame"]:,}     /     {first["seconds"]:.1f} s'
    label(1392, 32, clock, 25, 730, muted, True)
    label(46, 84, f'The routes split on floor {hud["floor"]}', 54, 1344)
    delay = (result["parent"]["shown"]["frame"] - first["frame"]) / 20
    caption = (f'Both had {hud["battery"]} units of charge on the same square. '
               f'The pictures show their positions {delay:.1f} s later.')
    label(48, 164, caption, 28, 1344, muted)
    pen.line((48, 214, 1392, 214), rule, 2)
    pen.line((48, 674, 1392, 674), rule, 2)
    label(48, 692, "Best visible scores", 37, 600)
    gap = result["first_gap"]
    window = f"Before the first clock gap at {gap / 20:.1f} s" if gap else "Full ten-minute game"
    label(1392, 698, window, 28, 720, muted, True)
    for i, (role, x, color) in enumerate(SIDES):
        track = result[role]
        key = track["request"]["params"].get("key")
        direction = key.removeprefix("Arrow") + " arrow" if key and key.startswith("Arrow") else key or "Skip"
        label(x, 240, track["label"], 36, 310, color)
        label(x + 648, 240, direction, 36, 315, ink, True)
        moved, peak = pictures[role]
        board = moved.crop(result["board_crop"]).resize((648, 306), Image.Resampling.NEAREST)
        canvas.paste(board, (x, 300))
        entry = track["arrival"]
        if entry:
            label(x, 631, f'Entered floor {entry["hud"]["floor"]} at {entry["seconds"]:.1f} s', 28, 385, muted)
            label(x + 648, 626, f'{entry["hud"]["battery"]} charge left', 34, 245, color, True)
        else:
            label(x, 631, "No next floor observed on this attempt", 28, 648, muted)
        # Keep the complete battery, nutrients, floor and score line together.
        counters = peak.crop(result["counter_crop"]).resize((1176, 72), Image.Resampling.NEAREST)
        y = 754 + 82 * i
        label(48, y + 23, track["label"], 28, 166, color)
        canvas.paste(counters, (216, y))
    return canvas


def make(bench, parent, trial, output, pin):
    cameras = bench / "maze-flower-approach/shared-arrow/ten-minutes"
    audit = bench / "maze-return-stairs/audit.py"
    scorer = bench / "round-entry/stock-flight/score.py"
    font = bench.parent / "site/fonts/dm-sans-bold.ttf"
    assert digest(cameras / "camera_stream.py") == CAMERA and digest(cameras / "camera_seek.py") == SEEK
    assert digest(audit) == AUDIT and digest(scorer) == SCORE and digest(font) == FONT
    sys.path.insert(0, str(cameras))
    inspect, accepted = run_path(str(audit))["inspect_rows"], run_path(str(scorer))["accepted"]
    before, old, left = recording(parent, PARENT, inspect, accepted)
    after, new, right = recording(trial, pin, inspect, accepted)
    for key in ("practice_date", "practice_seed_salt", "seed", "opening_layout"):
        assert before[key] == after[key], key
    gap = min(left["missing_frames"] + right["missing_frames"], default=None)
    count = (gap or 12000) // 4 - 1
    index = divergence(old, new, count)
    choice = old[index]
    assert choice["hud"] == new[index]["hud"] and choice["maze_tiles"] == new[index]["maze_tiles"]
    shown = next((i for i in range(index + 1, count)
                  if old[i]["image_sha256"] != new[i]["image_sha256"]), None)
    if shown is None:
        raise ValueError("No different pictures on the uninterrupted clock")
    attempt = max(a["ordinal"] for a in before["maze_attempts"] if a["first_observed_frame"] <= choice["frame"])
    left["label"] = "Revision 50"
    right["label"] = "Revision 63" if right["notebook"] == TRIAL else "Trial"
    result = dict(parent=left, trial=right, attempt=attempt, first_difference=point(choice),
                  equal_requests=index, first_gap=gap, uninterrupted_decisions=count,
                  board_crop=board_crop(choice["maze_tiles"].index("@")), counter_crop=(75, 0, 663, 36))
    pictures = {
        "parent": measure(parent, before, old, left, index, shown, count),
        "trial": measure(trial, after, new, right, index, shown, count),
    }
    canvas = draw(font, result, pictures)
    with output.open("xb") as handle:
        canvas.save(handle, "PNG", optimize=True)
    return dict(result, size=canvas.size, sha256=digest(output), bytes=output.stat().st_size)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for arg in ("bench", "parent", "trial", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--pin", help="Expected revision 63 notebook SHA-256")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(make(**vars(cli.parse_args())), indent=2, allow_nan=False))
