"""Line up the first attempts and mark the last four paid moves from the December 9 cameras."""
from argparse import ArgumentParser
import json
from pathlib import Path

from PIL import Image, ImageDraw

from check_cycle import HERE, OFFSETS, position, read
from fresh import load_case
from show_station import encode, film, pictures

SIDES = (("selected", "Selected player", "#ffbd7d"), ("trial", "New player", "#6cf5c5"))
PAPER = "#f4f5ed"
DARK = "#091721"
PANEL = "#142735"
MUTED = "#b7c8d3"


def arrow(draw, x, y, key, color):
    dx, dy = {"ArrowRight": (1, 0), "ArrowLeft": (-1, 0), "ArrowUp": (0, -1), "ArrowDown": (0, 1)}[key]
    def point(u, v):
        return x + u*dx - v*dy, y + v*dx + u*dy
    draw.line([point(-12, 0), point(12, 0)], fill=color, width=4)
    draw.line([point(1, -10), point(12, 0), point(1, 10)], fill=color, width=4)


def recent(rows, frame):
    # Only a pictured change in position or floor counts as a completed move.
    moves = []
    for i in range(128 // 4 - 1, frame // 4 - 2):
        row = rows[i]
        if row["key"] in OFFSETS:
            after = rows[i+2]
            if position(after) != position(row) or after["hud"]["floor"] != row["hud"]["floor"]:
                assert after["hud"]["battery"] == row["hud"]["battery"] - 1
                moves.append(row["key"])
    return moves


def pane(image, draw, slot, rows, shot, end):
    _, name, accent = SIDES[slot]
    row, jpeg = shot
    left = 47 + 685 * slot
    hud = row["hud"]
    frame = row["frame"]
    done = frame == end
    pos = position(row)
    assert pos >= 0
    key = row["key"] if not done else None
    camera = film.crop(jpeg, pos if done else 405, pos, accent, key)
    camera = camera.resize((660, 396), Image.Resampling.LANCZOS)
    draw.rounded_rectangle((left, 198, left+659, 774), radius=15, fill=PANEL)
    film.text(draw, left+20, 232, name, 27, accent, True)
    clock = f"Floor {hud['floor']}   /   {frame/20:.1f} s"
    film.text(draw, left+638, 232, clock, 25, PAPER, True, "rm")
    image.paste(camera, (left, 266))
    moves = recent(rows, frame)
    for i in range(4):
        x = left+20+i*58
        index = len(moves) - 4 + i
        draw.rounded_rectangle((x, 693, x+47, 741), 7, fill=DARK)
        if index >= 0:
            arrow(draw, x+24, 717, moves[index], accent if i == 3 else MUTED)
    count = f"{len(moves)} moves"
    if len(moves) == 1:
        count = "1 move"
    film.text(draw, left+267, 717, count, 26, PAPER, True)
    film.text(draw, left+638, 717, f"{hud['battery']} charge", 27, accent, True, "rm")


def display(shots, rows, tick, ends, heading, subtitle):
    image = Image.new("RGB", (1440, 810), DARK)
    draw = ImageDraw.Draw(image)
    film.text(draw, 47, 36, "SDCP    /    BLARGLIKE", 23, SIDES[1][2], True)
    film.text(draw, 1393, 36, "DECEMBER 9    /    FIRST ATTEMPTS", 22, MUTED, True, "rm")
    film.text(draw, 46, 99, heading, 49, PAPER, True)
    film.text(draw, 47, 153, subtitle, 28, MUTED)
    for slot, (name, _, _) in enumerate(SIDES):
        end = ends[name]
        pane(image, draw, slot, rows[name], shots[name][min(tick, end)], end)
    return image


def score_view(shots, moments, title, caption, stamp, counters):
    tick = max(item["frame"] for item in moments.values())
    image = film.overview(shots, tick, moments, "UBUNTU", freeze=True, sides=SIDES,
                          heading=(title, caption, "DECEMBER 9    /    " + stamp))
    # End each photographed counter strip after the score, before the high-score label.
    for slot, width in enumerate(counters):
        left = 48 + 684 * slot
        strip = image.crop((left + 17, 699, left + 17 + width, 759))
        image.paste("black", (left, 699, left + 660, 759))
        image.paste(strip, (left + (660 - width) // 2, 699))
    return image


def scenes(shots, report, rows):
    board = report["boards"]["dec09"]
    walk = report["walk"]
    ends = {name: part["arrival"] for name, part in walk.items()}

    def pair(tick, heading, subtitle):
        return display(shots, rows, tick, ends, heading, subtitle)

    start = "The stairs are four moves away."
    cost = "Both players just picked up a battery. Each step costs one charge."
    yield pair(128, start, cost), 28
    for tick in range(132, 144, 4):
        yield pair(tick, start, cost), 4

    for tick in range(144, 176, 4):
        yield pair(tick, "Watch the last four moves.",
                   "The arrow on the map shows the next key. The row below shows completed steps."), 5

    assert board["first_change"]["frame"] == 176
    for name, key in (("selected", "ArrowUp"), ("trial", "ArrowDown")):
        row = shots[name][176][0]
        assert row["key"] == key and row["hud"]["battery"] == 43
        assert recent(rows[name], 176)[-4:] == ["ArrowUp", "ArrowDown"] * 2
    yield pair(176, "Four moves. Back where I started.",
               "On the left, another lap. On the right, SDCP spots the repeat and turns toward the stairs."), 39
    for tick in range(180, ends["trial"], 4):
        yield pair(tick, "Down, then right.",
                   "I count a step once the picture shows a new position and one less charge."), 6

    original, trial = walk["selected"], walk["trial"]
    assert original["moves"] == 20 and original["food"] == trial["food"] == 2
    assert ends["trial"] < ends["selected"]
    for name, part in walk.items():
        assert recent(rows[name], part["arrival"]) == part["keys"]
    arrived = f'Floor two in {trial["moves"]} steps.'
    caption = "I paused the right side at the stairs. The player on the left is still getting its steps in."
    yield pair(ends["trial"], arrived, caption), 22
    for tick in range(ends["trial"] + 4, ends["selected"], 4):
        yield pair(tick, arrived, caption), 2

    spare = trial["charge"] - original["charge"]
    lead = original["seconds"] - trial["seconds"]
    assert spare == original["moves"] - trial["moves"]
    yield pair(ends["selected"], f"{lead:.1f} seconds sooner. {spare} more charge.",
               "Both reached the same floor with the same amount of food."), 37

    third = report["floor_three"]
    assert [len(third[name]["flowers"]) for name, _, _ in SIDES] == [2, 1]
    assert [third[name]["hud"]["battery"] for name, _, _ in SIDES] == [4, 17]
    assert [third[name]["hud"]["score"] for name, _, _ in SIDES] == [12, 9]
    title = "Floor three. More charge, one fewer flower."
    caption = "The new player arrived with 17 charge. The old one had 4. Both ran out here."
    yield score_view(shots, third, title, caption, "FIRST ATTEMPTS", (570, 547)), 42

    peaks = {name: board[name]["peak"] for name, _, _ in SIDES}
    earlier, later = peaks["selected"]["score"], peaks["trial"]["score"]
    assert earlier == later == 300
    for name, _, _ in SIDES:
        assert board[name]["attempts"][1]["peak_frame"] == peaks[name]["frame"]
    title = "Best in four minutes. 300 each."
    caption = "Both did best on the second try. Floor 15 × 20 food. I needed the new player to beat 300."
    yield score_view(shots, peaks, title, caption, "UBUNTU PRACTICE", (615, 615)), 43


def render(cache, destination):
    report = read(HERE / "results.json")
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    shots = {}
    rows = {}
    for name, role in (("selected", "parent"), ("trial", "trial")):
        rows[name], _, card, _, camera = load_case("dec09", role, plan, index, cache, study=HERE)
        assert card == report["boards"]["dec09"][name]
        walk = report["walk"][name]
        peak = card["peak"]
        third = report["floor_three"][name]
        requested = set(range(walk["start"], walk["arrival"] + 1, 4)) | {peak["frame"], third["frame"]}
        shots[name] = {row["frame"]: (row, jpeg) for row, jpeg in pictures(camera, index, cache, rows[name])
                       if row["frame"] in requested}
        assert set(shots[name]) == requested
        assert shots[name][walk["arrival"]][0]["image_sha256"] == walk["arrival_jpeg"]
        assert shots[name][third["frame"]][0]["image_sha256"] == third["jpeg"]
        assert shots[name][peak["frame"]][0]["image_sha256"] == peak["sha256"]
    return encode(shots, report, destination, lambda photos, data: scenes(photos, data, rows))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("destination", type=Path)
    if not __debug__:
        cli.error("Run with assertions enabled")
    args = cli.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(render(args.cache, args.destination), indent=2))
