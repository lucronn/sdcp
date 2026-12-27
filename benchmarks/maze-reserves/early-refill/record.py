"""Compare actual Ubuntu pictures at the wait, refill, and next two staircases."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

from replay import HERE, frames, read, restore_member, source
sys.path.insert(0, str(HERE.parent / "nearby-exit"))
import film

SIDES = (("selected", "Current player", film.ORANGE), ("ubuntu", "Earlier wait", film.MINT))
STAMP = "NOVEMBER 28     /     UBUNTU     /     "
FPS = 10


def sample(name, cache, requested):
    rows, _, camera, index = source(name, cache)
    stream = restore_member(camera, index, cache)
    shots = {r["frame"]: (r, raw) for r, raw in frames(stream, rows) if r["frame"] in requested}
    assert set(shots) == requested
    return shots


def move_label(row):
    key = row["params"].get("key")
    if not key:
        assert row["tool"] == "skip"
        return "Observing"
    board = row["maze_tiles"]
    delta = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}
    if board[board.index("@") + delta[key]] == "#":
        return "Wall tap"
    return key.removeprefix("Arrow")


def fifth_floor(photos, ticks):
    image, draw = film.canvas("Floor five. Zero vs one.", "Both arrived at the same time. Only one can move.",
                              STAMP + "ON ARRIVAL")
    for slot, (name, label, color) in enumerate(SIDES):
        row, jpeg = photos[name][ticks[name]]
        assert row["hud"]["battery"] == slot and row["hud"]["floor"] == 5
        x = 48 + slot * 684
        draw.rectangle((x, 232, x + 659, 762), fill=film.INK)
        film.text(draw, x + 22, 266, label, 29, color, True)
        film.text(draw, x + 638, 266, f"{row['seconds']:.1f} s", 26, film.PAPER, anchor="rm")
        with Image.open(BytesIO(jpeg)) as view:
            room = view.crop((391, 161, 937, 489)).resize((660, 396), Image.Resampling.LANCZOS)
            strip = view.crop((78, 0, 246, 38)).resize((235, 53), Image.Resampling.LANCZOS)
        image.paste(room, (x, 300))
        image.paste(strip, (x + 15, 703))
        caption = "Out of charge" if slot == 0 else "One move left"
        film.text(draw, x + 638, 728, caption, 27, color, True, "rm")
    return image


def panels(photos, ticks, title, line, stamp, center=None, stop=False):
    image, draw = film.canvas(title, line, STAMP + stamp)
    for slot, (name, _, _) in enumerate(SIDES):
        frame = ticks[name]
        pair = photos[name][frame]
        position = pair[0]["maze_tiles"].index("@")
        focus = center if center is not None else position
        film.pane(image, draw, slot, pair, focus, frame if stop else None,
                  sides=SIDES, action_label=None if stop else move_label(pair[0]))
    return image


def station(photo):
    row, jpeg = photo
    board = row["maze_tiles"]
    start = board.index("@")
    assert start == 192 and board[222:225] == "..b"
    assert row["hud"]["battery"] == 1 and row["key"] == "ArrowDown"
    image, draw = film.canvas("The battery is three steps away.", "I have one.", STAMP + "FLOOR FIVE")
    crop = film.crop(jpeg, start, start, film.MINT, "ArrowDown")
    tile = 76
    crop = crop.resize((tile * 12, round(tile * 7.2)), Image.Resampling.LANCZOS)
    left = (image.width - crop.width) // 2
    image.paste(crop, (left, 229))
    for i in range(3):
        x, y = left + tile * (6 + i), 229 + round(4.6 * tile)
        draw.ellipse((x - 32, y - 32, x + 32, y + 32), outline=film.ORANGE, width=5)
        film.text(draw, x, y + 55, str(i + 1), 24, film.ORANGE, True, "mm")
    return image


def render(selected, ubuntu, destination):
    result = read(HERE / "results.json")
    trial = result["ubuntu"]
    split = trial["attempt"]["choice"]["frame"]
    assert split == 2688 and trial["same_initial_jpegs"] >= split // 4
    assert trial["attempt"]["first_view"]["nearest_battery"] == {"cell": 224, "steps": 3}
    sections = {}
    for key in ("refill", "floor_four", "floor_five"):
        sections[key] = {name: result[name]["attempt"][key]["frame"] for name, _, _ in SIDES}
    peaks = {name: result[name]["game"]["peak"] for name, _, _ in SIDES}
    opening = trial["attempt"]["first_view"]["frame"]
    requested = set(range(split - 8, max(sections["refill"].values()) + 1, 4))
    requested.update(range(2864, 2885, 4))
    requested.update(range(3320, 3329, 4))
    shots = {}
    for name, cache in (("selected", selected), ("ubuntu", ubuntu)):
        ticks = requested | {sections["floor_four"][name], sections["floor_five"][name], peaks[name]["frame"]}
        if name == "ubuntu":
            ticks.add(opening)
        shots[name] = sample(name, cache, ticks)
        assert sha256(shots[name][peaks[name]["frame"]][1]).hexdigest() == peaks[name]["sha256"]
    assert shots["selected"][split][1] == shots["ubuntu"][split][1]
    assert [result[k]["attempt"]["floor_four"]["battery"] for k, _, _ in SIDES] == [27, 28]
    assert [result[k]["attempt"]["floor_five"]["battery"] for k, _, _ in SIDES] == [0, 1]
    assert all(result[k]["attempt"]["refill"]["battery"] == 49 for k, _, _ in SIDES)

    destination.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(destination)]
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        def hold(image, duration):
            nonlocal count
            pixels = image.tobytes()
            for _ in range(duration):
                encoder.stdin.write(pixels)
            count += duration

        def pair(tick, title, line, center, duration):
            ticks = {name: tick for name in shots}
            hold(panels(shots, ticks, title, line, "SLOW MOTION", center), duration)

        for tick in range(split - 8, split + 1, 4):
            pair(tick, "Why walk into a wall?", "Waiting for a flower costs a move. I tried making the battery pay for it.",
                 256, 28 if tick == split else 6)
        for tick in range(split + 4, max(sections["refill"].values()) + 1, 4):
            pair(tick, "Watch the charge counters.", "The player on the right waited. Both are heading to the orange battery.",
                 256, 5)
        hold(panels(shots, sections["refill"], "49 each.", "The battery covered the cost of the wait.",
                    "AT THE BATTERY", stop=True), 24)
        for tick in range(2864, 2885, 4):
            pair(tick, "Now the other player waits.", "The player on the left taps the wall after the refill. That costs one charge.",
                 184, 18 if tick == 2864 else 5)
        hold(panels(shots, sections["floor_four"], "One extra unit on floor four.",
                    "Both collected five nutrients. The player on the right kept one extra charge.",
                    "ON ARRIVAL", stop=True), 27)
        for tick in range(3320, 3328, 4):
            pair(tick, "The stairs cost one charge.", "Watch how much each player has left.",
                 325, 4)
        pair(3328, "The stairs cost one charge.", "Watch how much each player has left.", 325, 21)
        hold(fifth_floor(shots, sections["floor_five"]), 28)
        hold(station(shots["ubuntu"][opening]), 36)
        a, b = peaks["selected"], peaks["ubuntu"]
        assert a["score"] == b["score"] == 36
        title = f"Best in four minutes. {a['score']:,} vs {b['score']:,}."
        line = "One more move, then I ran out. Both players scored 36 on their next try."
        hold(film.overview(shots, max(p["frame"] for p in peaks.values()), peaks, "UBUNTU", freeze=True,
                           sides=SIDES, heading=(title, line, STAMP + "BEST SCORES")), 39)
    if encoder.returncode:
        raise RuntimeError("Video encoding failed")
    return dict(seconds=count / FPS, sha256=sha256(destination.read_bytes()).hexdigest(),
                cameras={name: {str(frame): data[0]["image_sha256"] for frame, data in samples.items()}
                         for name, samples in shots.items()})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for option in ("selected", "ubuntu", "destination"):
        parser.add_argument(option, type=Path)
    print(json.dumps(render(**vars(parser.parse_args())), indent=2))
