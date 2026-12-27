"""Rebuild the five-tile comparison from the original Dec 14 practice recording."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image, ImageDraw

from build_trial import HERE, PARENT, digest, read

sys.path.insert(0, str(PARENT))
from show_step import encode, film, load_case, pictures

CASE = "dec14"
START, BEFORE, PICKUP, CLEAR, LAST = 2280, 2300, 2304, 2312, 2340
TILE = 427
BG, PANEL, TYPE, MUTED = "#081521", "#142937", "#fffdf3", "#bfced6"
LIME, GOLD = "#8bf6c6", "#ffbc61"


def recording(cache):
    plan, index = read(PARENT / "series.json"), read(PARENT / "series-archives.json")
    rows, _, card, _, camera = load_case(CASE, "trial", plan, index, cache, study=PARENT)
    assert card == read(PARENT / "results.json")["boards"][CASE]["trial"]
    wanted = set(range(START, LAST + 1, 4))
    shots = {r["frame"]: (r, jpg) for r, jpg in pictures(camera, index, cache, rows)
             if r["frame"] in wanted}
    assert shots.keys() == wanted
    for tick in (PICKUP, PICKUP + 4):
        row = shots[tick][0]
        assert row["terrain_corrections"] == [
            dict(index=TILE, reference_frame=BEFORE, raw="#", value=".")]
        for reference in row["terrain_pictures"]:
            assert shots[reference["frame"]][0]["image_sha256"] == reference["sha256"]
    for tick in (BEFORE, PICKUP, PICKUP + 4, CLEAR):
        assert shots[tick][0]["maze_tiles"][TILE] == "."
    assert not shots[CLEAR][0].get("terrain_corrections")
    assert [shots[t][0]["hud"]["nutrients"] for t in (BEFORE, PICKUP)] == [24, 25]
    assert [shots[t][0]["maze_tiles"].index("@") for t in (PICKUP, CLEAR)] == [401, 400]
    step, = shots[CLEAR][0]["arrow_feedback"]
    assert step["issued_frame"] == PICKUP and step["key"] == "ArrowLeft" and step["status"] == "observed"
    return shots, index["files"][camera]["sha256"]


def inspect(shots, installed):
    sys.path.insert(0, str(installed))
    import agent
    import jpeg_rows

    package = read(HERE / "package.json")
    assert digest(installed.parent / "sdcp-contest.ipynb") == package["notebook"]
    archive = installed.parent / "practice-source.tar.gz"
    assert digest(archive) == package["source"]
    with tarfile.open(archive) as files:
        for name in ("jpeg_rows.py", "jpeg_rows.c"):
            assert (installed / name).read_bytes() == files.extractfile(name).read()
    assert digest(Path(agent.__file__)) == package["agent"]
    assert Path(jpeg_rows.__file__).parent == installed
    boards, strips, checks = {}, {}, []
    for tick in (BEFORE, PICKUP, PICKUP + 4, CLEAR):
        _, jpeg = shots[tick]
        assert jpeg_rows.read_frame(jpeg, 1600, 1000, 2) is not None
        with Image.open(BytesIO(jpeg)) as source:
            boards[tick] = source.resize((720, 480), Image.Resampling.BILINEAR,
                                         box=jpeg_rows.MazeBoardFilter.box)
        old, column = agent.MazeTerrain.window(boards[tick], TILE)
        patch = agent.NativeMazePatch(jpeg)
        strip, offset = agent.MazeTerrain.window(patch, TILE)
        assert patch.board is None and patch.window[0] == (120, 336, 240, 360)
        assert column == offset == 48 and strip.size == old.size == (120, 24)
        assert strip.tobytes() == old.tobytes()
        strips[tick] = strip
        caption = agent.MazeTerrain.lettering(strips[BEFORE], strip, column)
        assert caption == (tick in (PICKUP, PICKUP + 4))
        checks.append(dict(frame=tick, lettering=caption, rgb_sha256=sha256(strip.tobytes()).hexdigest()))
    return boards, strips, dict(notebook=package["notebook"], tile=TILE, checks=checks)


def canvas(title, subtitle, stamp):
    page = Image.new("RGB", (1440, 810), BG)
    pen = ImageDraw.Draw(page)
    film.text(pen, 48, 43, "SDCP    /    BLARGLIKE", 24, LIME, True)
    film.text(pen, 1392, 43, stamp, 24, MUTED, True, "rm")
    pen.line((48, 78, 1392, 78), fill="#35505f", width=2)
    film.text(pen, 46, 136, title, 58, TYPE, True)
    film.text(pen, 48, 202, subtitle, 31, MUTED)
    return page, pen


def outline(pen, box, color):
    pen.rounded_rectangle(box, 7, outline=BG, width=8)
    l, t, r, b = box
    pen.rounded_rectangle((l+2, t+2, r-2, b-2), 5, outline=color, width=4)


def play(shot, title, lead, mark=None):
    row, jpeg = shot
    hud = row["hud"]
    stamp = f"SLOW MOTION     /     FLOOR {hud['floor']}     /     {hud['score']} POINTS     /     {row['seconds']:.1f} s"
    page, pen = canvas(title, lead, stamp)
    # Magnify the original camera at 80 display pixels per tile.
    scale = 1000 / 22
    x0, y0 = 800 - 15.9 * scale, 11.5 * scale
    with Image.open(BytesIO(jpeg)) as source:
        scene = source.resize((1344, 528), Image.Resampling.LANCZOS,
                              box=(x0, y0, x0 + 16.8 * scale, y0 + 6.6 * scale))
    page.paste(scene, (48, 248))
    if mark:
        y, x = divmod(TILE, 30)
        left, top = 48 + round((x + 0.9) * 80), 248 + round((y - 10.5) * 80)
        outline(pen, (left-7, top-7, left+87, top+87), mark)
    return page


def compare_time(strips):
    page, pen = canvas("The word “Battery” looks like a wall.",
                       "SDCP checks the same five tiles a fifth of a second apart.", "FLOOR 17    /    CLOSE-UP")
    for y, tick, tag, color in [(284, BEFORE, "Before", LIME), (530, PICKUP, "Pickup", GOLD)]:
        film.text(pen, 48, y+57, tag, 39, color, True)
        film.text(pen, 48, y+114, f"{tick / 20:.1f} s", 32, MUTED)
        page.paste(strips[tick].resize((960, 192), Image.Resampling.NEAREST), (380, y))
        outline(pen, (757, y-7, 963, y+199), color)
    return page


def two_readers(board, strip, zoom):
    if zoom < 1:
        page, pen = canvas("How much needs a second look?",
                           "Both readers scan the whole screen first. Here’s what each rebuilds for this check.",
                           "115.2 s    /    RECHECK")
    else:
        page, pen = canvas("All 2,880 pixels match.",
                           "Both readings show the same lettering over the open floor.",
                           "115.2 s    /    SAME PICTURE")
    # A common grid shows where the strip sits. Only photographed pixels are enlarged.
    for x, name, count, color in [(48, "Previous reader", 600, GOLD), (732, "New reader", 5, LIME)]:
        pen.rectangle((x, 246, x+659, 767), PANEL)
        film.text(pen, x+20, 289, name, 31, color, True)
        film.text(pen, x+638, 289, f"{count} tiles", 29, TYPE, True, "rm")
        base = Image.new("RGB", (630, 420), BG)
        if count == 600:
            base = board.resize(base.size, Image.Resampling.LANCZOS)
        else:
            grid = ImageDraw.Draw(base)
            for pos in range(0, 630, 21):
                grid.line((pos, 0, pos, 420), fill=PANEL)
            for pos in range(0, 420, 21):
                grid.line((0, pos, 630, pos), fill=PANEL)
        page.paste(Image.blend(base, Image.new("RGB", base.size, BG), zoom), (x+15, 333))
        width = round(105 + zoom * 495)
        height = round(width / 5)
        left, top = x + round(120 - 90*zoom), round(627 - 144*zoom)
        source = board.crop((120, 336, 240, 360)) if count == 600 else strip
        page.paste(source.resize((width, height), Image.Resampling.NEAREST), (left, top))
        outline(pen, (left-7, top-7, left+width+7, top+height+7), color)
        if zoom == 1:
            film.text(pen, x+330, 682, "120 × 24 pixels", 31, TYPE, True, "mm")
    return page


def scenes(shots, views):
    shots = shots[CASE]
    boards, strips = views
    for tick in range(START, PICKUP, 4):
        yield play(shots[tick], "Can a snack build a wall?",
                   "Watch the floor to the left of the yellow robot when it picks up food."), 11 if tick == START else 6
    yield play(shots[PICKUP], "A new wall. Apparently.",
               "A pickup message covers part of the floor. The first scan reads it as a wall.", GOLD), 41
    yield compare_time(strips), 47
    cut = boards[PICKUP], strips[PICKUP]
    yield two_readers(*cut, 0), 52
    for i in range(1, 13):
        t = i / 13
        yield two_readers(*cut, t*t*(3-2*t)), 1
    yield two_readers(*cut, 1), 41
    for tick in range(PICKUP, LAST + 1, 4):
        mark = GOLD if tick < CLEAR else LIME
        hold = 22 if tick == CLEAR else 6
        yield play(shots[tick], "The letters fade. The floor stays put.",
                   "SDCP kept that square open. A clear view confirms it 0.4 seconds later.", mark), hold


def render(cache, installed, destination):
    shots, camera = recording(cache)
    boards, strips, checked = inspect(shots, installed)
    video = encode({CASE: shots}, (boards, strips), destination, scenes)
    return dict(board=CASE, camera=camera, **checked, **video)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("installed", type=Path, help="Trial's installed directory containing the compiled JPEG helper")
    parser.add_argument("destination", type=Path)
    if not __debug__:
        parser.error("Run with assertions enabled")
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(render(args.cache.resolve(), args.installed.resolve(), args.destination), indent=2))
