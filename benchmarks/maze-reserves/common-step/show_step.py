"""Show the exact maze camera, the possible flower positions and both players' replies."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

from check_steps import HERE
from fresh import load_case, read
from repeat import pictures
from route_check import _distances, _neighbors, check_route

sys.path.insert(0, str(HERE.parent / "station-approach"))
from show_station import encode, film

SIDES = (("selected", "Current SDCP", film.ORANGE), ("trial", "Early moves", film.MINT))
PINK = "#ff97aa"


def closeup(jpeg, center):
    row, col = divmod(center, 30)
    left = min(max(col-5, 0), 20)
    top = min(max(row-3, 0), 14)
    with Image.open(BytesIO(jpeg)) as source:
        assert source.size == (1600, 1000)
        tile = 1000 / 22
        ox = 800 - (15-left)*tile
        oy = (top+1)*tile
        photo = source.crop(tuple(round(v) for v in (ox, oy, ox+10*tile, oy+6*tile)))
        photo = photo.resize((660, 396), Image.Resampling.NEAREST)

    def point(cell):
        y, x = divmod(cell, 30)
        return (x-left)*66+33, (y-top)*66+33

    return photo, point


def ring(draw, point, color, radius=31):
    x, y = point
    box = x-radius, y-radius, x+radius, y+radius
    draw.rounded_rectangle(box, 9, outline=film.INK, width=7)
    draw.rounded_rectangle(box, 9, outline=color, width=4)


def pane(image, draw, slot, heading, clock, photo, label, value):
    color = SIDES[slot][2]
    x = 48 + 684 * slot
    draw.rectangle((x, 232, x+659, 762), fill=film.INK)
    film.text(draw, x+20, 266, heading, 28, color, True)
    film.text(draw, x+638, 266, clock, 25, film.PAPER, anchor="rm")
    image.paste(photo, (x, 300))
    film.text(draw, x+20, 728, label, 26, color, True)
    film.text(draw, x+638, 728, value, 25, film.PAPER, anchor="rm")


def split(shots, step, frame, title, lead, date):
    image, draw = film.canvas(title, lead, date + "     /     SLOW MOTION")
    for slot, (side, name, color) in enumerate(SIDES):
        row, jpeg = shots[side][frame]
        photo, point = closeup(jpeg, step["end"])
        focus = point(row["maze_tiles"].index("@"))
        assert 0 <= focus[0] < 660 and 0 <= focus[1] < 396
        ring(ImageDraw.Draw(photo), focus, color)
        key = row["key"]
        action = "Press " + key.removeprefix("Arrow") if key else "Wait"
        hud = row["hud"]
        pane(image, draw, slot, name, f"{row['seconds']:.1f} s", photo, action,
             f"{hud['battery']} charge    /    {hud['nutrients']} food")
    return image


def alternatives(shots, step, date):
    row, jpeg = shots["trial"][step["issued"]]
    board = row["maze_tiles"]
    via, end, flower = step["middle"], step["end"], step["flower"]
    assert check_route(board, step["start"], via, end, flower) == step["route"]
    options = [flower] + [c for c in _neighbors(flower) if board[c] != "#"]
    direction = step["second"].removeprefix("Arrow")
    for index, target in enumerate(options, 1):
        distance = _distances(board, target)
        assert distance[via] == distance[end] + 1
        title = f"One move works in all {len(options)} cases."
        lead = f"The flower can stay put or move one square. {direction} always gets me closer."
        image, draw = film.canvas(title, lead, date + "     /     ROUTE CHECK")
        photo, point = closeup(jpeg, end)
        assert all(0 <= point(cell)[0] < 660 and 0 <= point(cell)[1] < 396 for cell in options)
        camera = ImageDraw.Draw(photo)
        ring(camera, point(step["start"]), film.ORANGE)
        ring(camera, point(flower), PINK)
        pane(image, draw, 0, "Game camera", f"{row['seconds']:.1f} s", photo, "Robot in yellow", "Flower in red")

        # Draw the alternative on a separate map so the original camera stays unaltered.
        graph = Image.new("RGB", (660, 396), "#0a1926")
        pen = ImageDraw.Draw(graph)
        for cell, char in enumerate(board):
            x, y = point(cell)
            if 0 <= x < 660 and 0 <= y < 396 and char not in "#>":
                pen.rounded_rectangle((x-31, y-31, x+31, y+31), 5, fill="#244259")
        for option in options:
            x, y = point(option)
            pen.ellipse((x-13, y-13, x+13, y+13), fill=PINK if option == target else None, outline=PINK, width=3)
        x, y = point(target)
        pen.ellipse((x-20, y-20, x+20, y+20), outline=PINK, width=3)
        x, y = point(via)
        u, v = point(end)
        dx, dy = (u-x)//66, (v-y)//66
        pen.ellipse((x-11,y-11,x+11,y+11), fill=film.MINT)
        # End the arrow before a target that could be on the next square.
        tip = x+43*dx, y+43*dy
        pen.line((x,y,*tip), fill=film.MINT, width=7)
        for sign in (-1,1):
            pen.line((*tip, x+31*dx+sign*12*dy, y+31*dy+sign*12*dx), fill=film.MINT, width=6)
        pane(image, draw, 1, "Possible next position", f"{index} of {len(options)}", graph,
             "Press " + direction, f"Distance    {distance[via]} → {distance[end]}")
        yield image, 15


def scoreboard(report, title, conclusion):
    image, draw = film.canvas(title, "Best score in four minutes. The game multiplies food by floor.",
                              "UBUNTU     /     FOUR NEW MAZES")
    draw.rectangle((48, 232, 1391, 686), fill=film.INK)
    columns = (92, 765, 1060, 1348)
    for i, (name, color) in enumerate(zip(("Practice board", "Current SDCP", "Early moves", "Change"),
                                         (film.PAPER, film.ORANGE, film.MINT, film.PAPER))):
        film.text(draw, columns[i], 282, name, 28, color, True, "rm" if i else "lm")
    draw.line((92, 319, 1348, 319), fill=film.DIM, width=2)
    for i, board in enumerate(report["boards"].values()):
        y = 370 + 86*i
        film.text(draw, columns[0], y, "December " + board["date"][-2:], 31, film.PAPER)
        for col, (side, _, color) in enumerate(SIDES, 1):
            value = board[side]["peak"]["score"]
            film.text(draw, columns[col], y, f"{value:,}", 36, color, True, "rm")
        diff = board["delta"]
        film.text(draw, columns[3], y, f"{diff:+,}" if diff else "Tie", 34, film.PAPER, True, "rm")
    film.text(draw, 48, 737, conclusion, 29, film.DIM)
    return image


def scenes(shots, report, case):
    board = report["boards"][case]
    step = board["steps"][0]
    tick = step["issued"]
    assert step["route"]["tied_cases"] > 0
    date = "DECEMBER " + board["date"][-2:]
    assert board["first_change"]["frame"] == tick and step["confirmed"]
    assert shots["selected"][tick][1] == shots["trial"][tick][1]
    first = step["first"].removeprefix("Arrow")
    second = step["second"].removeprefix("Arrow")

    def moment(frame, title, lead):
        return split(shots, step, frame, title, lead, date)

    yield moment(tick-4, "Can I get a move ahead of the screen?",
                 f"Both robots press {first} to chase the red flower. Each step costs one charge."), 33
    yield moment(tick, "The game accepted the key.",
                 f"The picture hasn’t caught up. On the right, SDCP already presses {second}."), 34
    yield from alternatives(shots, step, date)
    assert shots["selected"][tick+4][0]["key"] == step["second"]
    yield moment(tick+4, f"Now the left robot presses {second}.",
                 "Both robots moved down. The one on the right sent its second key 0.2 seconds ago."), 30
    assert case == "dec13" and (first, second) == ("Down", "Right")
    assert shots["selected"][tick+8][0]["maze_tiles"].index("@") == step["middle"]
    assert shots["trial"][tick+8][0]["maze_tiles"].index("@") == step["end"]
    yield moment(tick+8, "One square ahead.",
                 "The robot on the right has moved twice. The one on the left has moved once."), 26
    for side in shots:
        hud = shots[side][tick+12][0]["hud"]
        assert (hud["nutrients"], hud["battery"]) == (1, 47)
    yield moment(tick+12, "Watch the food counter.", "Both robots have one food and 47 charge."), 16
    for side, offset in (("trial", 16), ("selected", 20)):
        assert all(shots[side][t][0]["hud"]["nutrients"] == 1 for t in range(tick, tick+offset, 4))
        assert shots[side][tick+offset][0]["hud"]["nutrients"] == 2
    yield moment(tick+16, "Lunch is 0.2 seconds earlier.",
                 "The robot on the right just collected the flower. Its food went from one to two."), 32
    for frame in range(tick+20, tick+60, 4):
        yield moment(frame, "Same route. A fifth of a second apart.",
                     "Each step plays in slow motion. The clocks show game time."), 5

    peaks = {side: board[side]["peak"] for side, _, _ in SIDES}
    assert peaks["selected"]["nutrients"] == peaks["trial"]["nutrients"] == 49
    assert (peaks["selected"]["floor"], peaks["trial"]["floor"]) == (31, 32)
    assert board["common_score"]["seconds_ahead"] == 5.6
    title = "One extra floor. 49 more points."
    caption = "The new player hit 1,519 points 5.6 seconds sooner and made it to floor 32."
    yield film.overview(shots, 4800, peaks, "UBUNTU", sides=SIDES, freeze=True,
                        heading=(title, caption, date + "     /     BEST SCORES")), 37
    coverage = report["coverage"]
    conclusion = (f"I checked {coverage['confirmed']} early moves on camera. "
                  f"{coverage['tied']} had more than one shortest path.")
    changes = [b["delta"] for b in report["boards"].values()]
    assert changes.count(0) == 1 and sum(delta > 0 for delta in changes) == 3
    yield scoreboard(report, "Three higher scores and a tie.", conclusion), 54


def render(cache, case, destination):
    report = read(HERE / "results.json")
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    board = report["boards"][case]
    tick = board["first_change"]["frame"]
    shots = {}
    for side, role in (("selected", "parent"), ("trial", "trial")):
        rows, _, card, _, camera = load_case(case, role, plan, index, cache, study=HERE)
        assert card == board[side]
        requested = set(range(tick-4, tick+60, 4)) | {card["peak"]["frame"]}
        shots[side] = {r["frame"]: (r, photo) for r, photo in pictures(camera, index, cache, rows)
                       if r["frame"] in requested}
        assert set(shots[side]) == requested
        assert shots[side][card["peak"]["frame"]][0]["image_sha256"] == card["peak"]["sha256"]
    receipt = encode(shots, report, destination, lambda images, data: scenes(images, data, case))
    return dict(board=case, **receipt)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("case")
    parser.add_argument("destination", type=Path)
    if not __debug__:
        parser.error("Run with assertions enabled")
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(render(args.cache, args.case, args.destination), indent=2))
