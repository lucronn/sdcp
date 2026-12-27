"""Compare battery budgets with original Ubuntu game pictures on the December 6 practice maze."""
from argparse import ArgumentParser
from collections import deque
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

from verify_station import HERE, FORK, load, read
from station_limit import neighbors, stationary
from repeat import pictures

sys.path.insert(0, str(HERE.parent / "nearby-exit"))
import film

FPS = 10
SIDES = (("selected", "Current SDCP", film.ORANGE), ("ubuntu", "Battery detour", film.MINT))
STAMP = "DECEMBER 6     /     UBUNTU     /     "


def route(board, stops):
    """Walk only to the next specified pickup and stop on first contact with the stairs."""
    start = board.index("@")
    queue = deque([(start, 0, [start])])
    seen = {(start, 0)}
    while queue:
        pos, count, path = queue.popleft()
        if board[pos] == ">":
            if count == len(stops):
                return path
            continue
        for cell in neighbors(board, pos):
            if board[cell] == "f":
                continue
            n = count
            if board[cell] == "b" and cell not in stops[:count]:
                if count == len(stops) or cell != stops[count]:
                    continue
                n += 1
            if (cell, n) not in seen:
                seen.add((cell, n))
                queue.append((cell, n, path + [cell]))
    raise ValueError("Unreachable proposed stop")


def routes(shots, detour):
    if detour:
        title = "Eight extra steps cost two charge."
        lead = "I can pick up a second battery and get closer to the red flower. Catching it adds ten."
    else:
        title = "19 charge. The stairs are 19 steps away."
        lead = "Walking costs one charge. Stepping on an orange battery adds five instead."
    image, draw = film.canvas(title, lead, STAMP + "ROUTE ESTIMATES")
    for i, (host, name, color) in enumerate(SIDES):
        row, jpeg = shots[host][FORK]
        board = row["maze_tiles"]
        assert row["hud"]["battery"] == 19 and row["hud"]["floor"] == 22
        x = 48 + 684 * i
        stops = [165, 399] if i and detour else [399]
        path = route(board, stops)
        steps = len(path) - 1
        charge = 19 - steps + 6 * len(stops)
        assert steps == (27 if i and detour else 19)
        draw.rectangle((x, 232, x + 659, 762), fill=film.INK)
        if not i or detour:
            film.text(draw, x+22, 266, name, 29, color, True)
            film.text(draw, x+638, 266, f"{steps} steps", 26, film.PAPER, anchor="rm")
        else:
            film.text(draw, x+22, 266, "What I can see", 29, color, True)
            film.text(draw, x+638, 266, "186.2 s", 26, film.PAPER, anchor="rm")
        with Image.open(BytesIO(jpeg)) as frame:
            photo = frame.crop((118, 45, 1482, 955)).resize((594, 396), Image.Resampling.LANCZOS)
        # Draw on a supersampled layer to preserve the photographed icons.
        overlay = Image.new("RGBA", (1188, 792))
        marks = ImageDraw.Draw(overlay)

        def point(cell):
            y, col = divmod(cell, 30)
            return round((col + 0.5) * 39.6), round((y + 0.5) * 39.6)

        if not i or detour:
            for cell in set(path[1:-1]).difference(stops):
                cx, cy = point(cell)
                marks.ellipse((cx-8, cy-8, cx+8, cy+8), fill=color, outline=film.INK, width=2)
            for cell in stops:
                cx, cy = point(cell)
                marks.ellipse((cx-26, cy-26, cx+26, cy+26), outline=color, width=5)
            label = f"{len(stops)} {'batteries' if i else 'battery'}"
            outcome = f"{charge} charge left"
        else:
            for cell in (165, 132):
                cx, cy = point(cell)
                marks.ellipse((cx-28, cy-28, cx+28, cy+28), outline=color, width=5)
            label, outcome = "Battery above me", "4 steps"
        cx, cy = point(path[0])
        marks.rounded_rectangle((cx-26, cy-26, cx+26, cy+26), 6, outline=color, width=5)
        mask = overlay.resize(photo.size, Image.Resampling.LANCZOS)
        photo.paste(mask, mask=mask)
        image.paste(photo, (x + 33, 300))
        film.text(draw, x+22, 728, label, 27, color, True)
        film.text(draw, x+638, 728, outcome, 27, film.PAPER, anchor="rm")
    return image


def closeup(shots, ticks, centers, title, line, labels=None, *, arrived=False):
    image, draw = film.canvas(title, line, STAMP + "GAME CAMERAS")
    for i, (host, _, _) in enumerate(SIDES):
        tick = ticks[i]
        film.pane(image, draw, i, shots[host][tick], centers[i], tick if arrived else None,
                  sides=SIDES, action_label=labels[i] if labels else None)
    return image


def scenes(shots, results):
    current, detour = [results["games"][host]["crossing"] for host, _, _ in SIDES]
    flower, first, second, catch = detour["pickups"]
    battery, *catches = current["pickups"]
    assert [(p["kind"], p["frame"], p["battery"]) for p in (flower, first, second)] == [
        ("flower", 3780, 23), ("battery", 3788, 28), ("battery", 3888, 20)]
    assert battery["at"] == second["at"] == 399 and battery["battery"] == 15
    assert len(catches) == 2 and all(p["floor"] == 23 and p["kind"] == "flower" for p in [*catches, catch])

    yield routes(shots, False), 36
    yield routes(shots, True), 40
    yield closeup(shots, (FORK, FORK), (223, 223), "After 930 identical decisions.",
                  "Same game, same clock. Both players see the battery above the robot.",
                  ("Left toward the exit", "Up toward the battery")), 31
    for tick in range(FORK + 4, flower["issued"], 4):
        centers = (223 if tick < 3748 else 371, 223)
        yield closeup(shots, (tick, tick), centers, "I tried the longer way.",
                      "The box follows the robot. The arrow shows the key it just sent."), 4

    yield closeup(shots, (flower["issued"],) * 2, (371, 223), "The flower came within reach.",
                  "On the right I can take the flower above me, then the battery beside me."), 27
    yield closeup(shots, (flower["frame"],) * 2, (371, 223), "The flower paid first.",
                  "My charge went from 13 to 23. I also picked up one nutrient."), 25
    yield closeup(shots, (first["frame"],) * 2, (371, 223), "One step to the battery.",
                  "That took me to 28 charge. I still had another battery on the way out."), 26

    # Pair the same milestones on the two clocks from here on.
    yield closeup(shots, (battery["frame"], second["frame"]), (400, 400),
                  "Both routes pass this battery.",
                  "I reached it 4.8 seconds later on the detour.",
                  ("First battery", "Second battery")), 29

    entries = [game["floors"][1] for game in (current, detour)]
    assert [(p["floor"], p["battery"]) for p in entries] == [(23, 6), (23, 11)]
    left, right = [p["frame"] for p in entries]
    gap = right - left
    assert gap == second["frame"] - battery["frame"] == catch["frame"] - catches[0]["frame"] == 96
    yield closeup(shots, (left, right), (315, 315), "I reached floor 23 with 11 charge.",
                  "The detour earned me five extra units of charge and one nutrient.", arrived=True), 28
    yield closeup(shots, (catches[0]["frame"], catch["frame"]), (258, 258), "A flower apiece.",
                  "Both players caught the flower above the robot. Watch the robot on the right.",
                  ("First catch", "First catch")), 28

    start = catch["frame"] + 8
    steps = [shots["ubuntu"][tick][0] for tick in range(start, start + 33, 8)]
    assert [r["maze_tiles"].index("@") for r in steps] == [289, 259, 289, 259, 289]
    assert [r["hud"]["battery"] for r in steps] == [15, 14, 13, 12, 11]
    for tick in range(start, start + 33, 4):
        yield closeup(shots, (tick - gap, tick), (258, 258), "Up. Down. Up. Down.",
                      "I spent four units of charge getting back to the same square."), 5

    tie = catches[1]["frame"]
    yield closeup(shots, (tie, tie + gap), (258, 351),
                  "Both players now have 43 nutrients.",
                  "A second catch on the left made up the difference.",
                  ("Second catch", "Heading for stairs")), 27

    peaks = {host: results["games"][host]["card"]["peak"] for host, _, _ in SIDES}
    ticks = tuple(p["frame"] for p in peaks.values())
    for (host, _, _), charge in zip(SIDES, (1, 3)):
        row = shots[host][peaks[host]["frame"]][0]
        assert row["hud"] == dict(floor=24, nutrients=43, battery=charge, score=1032)
        assert stationary(row["maze_tiles"], charge)["nearest_battery"] == 4
    yield closeup(shots, ticks, (500, 500), "One step short.",
                  "The nearest battery is two steps up and two left. I arrived with three charge.",
                  arrived=True), 36
    yield film.overview(shots, max(ticks), peaks, "UBUNTU", sides=SIDES, freeze=True,
                        heading=("1,032 points each.", "Floor 24 × 43 nutrients. I kept the current player.",
                                 STAMP + "BEST SCORES")), 36


def encode(shots, results, destination, sequence=scenes):
    destination.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1440x810",
            "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination)]
    count = 0
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for image, duration in sequence(shots, results):
            pixels = image.tobytes()
            for _ in range(duration):
                encoder.stdin.write(pixels)
            count += duration
    if encoder.returncode:
        raise RuntimeError("Failed to encode the comparison")
    return dict(seconds=count / FPS, sha256=sha256(destination.read_bytes()).hexdigest(),
                cameras={host: {str(f): r["image_sha256"] for f, (r, _) in photos.items()}
                         for host, photos in shots.items()})


def render(cache, destination):
    report = read(HERE / "results.json")
    assert report["ubuntu"]["identical_prefix"]
    shots = {}
    for host, _, _ in SIDES:
        rows, _, card, camera, index = load(host, cache)
        game = report["games"][host]
        assert card == game["card"]
        requested = set(range(FORK, card["peak"]["frame"] + 1, 4))
        shots[host] = {row["frame"]: (row, jpeg) for row, jpeg in pictures(camera, index, cache, rows)
                       if row["frame"] in requested}
        assert set(shots[host]) == requested
    return encode(shots, report, destination)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with verification enabled")
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(render(args.cache, args.destination), indent=2))
