"""Replay the four missing cells, second Left and row clear on board U."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw
from measure_bar import comparison, press, recording
from visibility import same_color

HERE = Path(__file__).resolve().parent
LANDING = HERE.parent / "landing-frame"
sys.path.insert(0, str(LANDING))
style = spec_from_file_location("landing_film", LANDING / "film.py")
art = module_from_spec(style)
style.loader.exec_module(art)

text, court = art.text, art.court
DECISION = 1540
TITLE = "Four missing squares cost me 28.6 seconds"


def verify(previous, trial):
    result = comparison(previous, trial, DECISION)
    if not result["passed"]:
        raise ValueError(result["reason"])
    assert previous.seed == 3442637417
    assert result["selected_waits"] == 143 and result["selected_resume"] == 2112
    press(previous, result["selected_resume"], ("ArrowDown",))
    assert result["rows"] == [18] and result["clear_frame"] < result["selected_resume"]
    assert result["clear"]["landing"] == [[18, c] for c in range(1, 5)]
    landed, entry = previous.board_at(1535), previous.board_at(1536)
    orange = landed.keys() - entry.keys()
    cyan = entry.keys() - landed.keys()
    assert orange == {(17, 8), (17, 9), (18, 9), (19, 9)}
    assert cyan == {(0, c) for c in range(3, 7)}
    assert same_color([(255, 165, 0), *(landed[p] for p in orange)])
    assert same_color([(0, 255, 255), *(entry[p] for p in cyan)])
    return result


def page(stamp, title=None):
    image = Image.new("RGB", art.SIZE, art.INK)
    draw = ImageDraw.Draw(image)
    text(draw, 48, 43, "SDCP    /    FALLING BLOCKS    /    PRACTICE BOARD U", 23, art.MINT)
    text(draw, 1392, 43, stamp, 23, art.MUTED, "rm")
    draw.line((48, 78, 1392, 78), art.RULE, 2)
    if title:
        text(draw, 46, 148, title, 55)
    return image, draw


def outline_landing(draw, x, y, cell, color):
    # Trace just the four cells. The blue cell in the inside corner stays put.
    outline = [(0, 0), (2, 0), (2, 3), (1, 3), (1, 1), (0, 1), (0, 0)]
    draw.line([(x + col * cell, y + row * cell) for col, row in outline], color, 4, joint="curve")


def redraw(camera):
    image, draw = page("50 ms BETWEEN PICTURES", TITLE)
    for x, tick, label in ((48, 1535, "Orange lands"), (505, 1536, "Orange vanishes"),
                           (962, 1537, "Orange returns")):
        color = art.GOLD if tick == 1536 else art.WHITE
        text(draw, x, 236, art.stamp(tick), 26, art.MUTED)
        court(image, camera, tick, x, 278, 0, 3, 43)
        court(image, camera, tick, x, 424, 15, 5, 43)
        outline_landing(draw, x + 344, 510, 43, color)
        text(draw, x, 711, label, 36, color)
    yield image, 90

    image, draw = page("NEXT DECISION    /    " + art.stamp(DECISION), "Which squares are actually moving?")
    for x, start, label in ((48, 0, "A new bar at the top"), (732, 15, "The orange piece at rest")):
        text(draw, x, 250, label, 35, art.MUTED)
        court(image, camera, DECISION, x, 294, start, 5, 66)
    draw.rounded_rectangle((240, 354, 516, 431), 7, outline=art.MINT, width=4)
    outline_landing(draw, 1260, 426, 66, art.GOLD)
    text(draw, 48, 719, "The old player counted eight. The new one remembered where orange landed.",
         32, bold=False)
    yield image, 81


def shifts(cameras, result):
    first, second = result["first_shift"], result["second_shift"]
    for tick in range(DECISION, second + 1):
        if tick < first:
            title = "Both pressed Left. The bar has only moved down."
        elif tick < second:
            title = "The first Left moves both bars."
        else:
            title = "The second Left lines up the bar with the gap."
        image, draw = page(art.stamp(tick), title)
        for camera, x, name, action, color in (
            (cameras[0], 48, "Old player", "Wait", art.GOLD),
            (cameras[1], 732, "New player", "Press Left again", art.MINT),
        ):
            text(draw, x, 229, name, 34, color)
            text(draw, x + 660, 229, action + " at 77 s", 29, art.WHITE, "rm")
            court(image, camera, tick, x, 269, 0, 3, 66)
            court(image, camera, tick, x, 493, 16, 4, 66)
            # Project the edges of the four empty cells up to the bar.
            for edge in (x + 66, x + 330):
                for y in range(410, 615, 18):
                    draw.line((edge, y, edge, y + 9), art.MUTED, 2)
            draw.rectangle((x + 66, 625, x + 329, 690), outline=art.WHITE, width=3)
        yield image, {DECISION: 44, first: 30, second: 51}.get(tick, 3)


def follow(cameras, result):
    """Follow both clocks at normal speed to the clear and 6× to the next key."""
    placed, clear = result["clear"]["piece_frame"], result["clear_frame"]
    resume = result["selected_resume"]
    # At the Down decision the previous bar blinks out. Show the picture just after it.
    ticks = [*range(result["second_shift"] + 1, clear + 1), *range(clear + 6, resume, 6), resume + 1]
    for tick in ticks:
        pause = {placed: 36, clear: 34, resume + 1: 56}.get(tick)
        speed = "PAUSED" if pause else "REAL TIME" if tick < clear else "6× SPEED"
        image, draw = page(f"{speed}    /    {art.stamp(tick)}")
        for camera, x in zip(cameras, (378, 742)):
            court(image, camera, tick, x, 124, 0, 20, 32)
        waits = min(result["selected_waits"], (tick - DECISION) // 4 + 1)
        text(draw, 48, 183, "Old player", 38, art.GOLD)
        text(draw, 48, 310, "Skipped turns", 29, art.MUTED)
        text(draw, 45, 392, str(waits), 78)
        text(draw, 48, 538, "Next move" if tick >= resume else "Elapsed", 29, art.MUTED)
        text(draw, 46, 615, f"{(min(tick, resume) - DECISION) / art.FPS:.2f} s", 59, art.GOLD)
        text(draw, 48, 681, "since the first skip", 27, art.MUTED)

        text(draw, 1102, 183, "New player", 38, art.MINT)
        text(draw, 1102, 310, "Target row", 29, art.MUTED)
        status = "Cleared" if tick >= clear else "Full" if tick >= placed else "Open"
        text(draw, 1100, 392, status, 60)
        if tick in (placed, clear):
            draw.rectangle((737, 695, 1066, 736), outline=art.MINT, width=4)
        if tick >= clear:
            text(draw, 1102, 538, "Time to clear", 29, art.MUTED)
            text(draw, 1100, 615, f"{(clear - DECISION) / art.FPS:.2f} s", 59, art.MINT)
            text(draw, 1102, 681, "since the first skip", 27, art.MUTED)
        yield image, pause or 1


def finish(cameras, sources, result):
    pair = json.loads((HERE / "results.json").read_bytes())["boards"]["u"]
    assert result["passed"] and result == pair["bar"]
    image, draw = page("THREE MINUTES EACH    /    FINAL PICTURES")
    for x, left, camera, path, role, label, color in (
        (378, 48, cameras[0], sources[0], "selected", "Old player", art.GOLD),
        (742, 1102, cameras[1], sources[1], "trial", "New player", art.MINT),
    ):
        game = pair[role]
        assert not game["failures"] and game["archive_sha256"] == sha256(path.read_bytes()).hexdigest()
        assert game["ending_pile"]["final_picture"] == camera.timeline[3596]
        assert game["rows"] == sum(len(event["rows"]) for event in game["clears"] if event["verified"])
        court(image, camera, 3596, x, 124, 0, 20, 32)
        text(draw, left, 183, label, 38, color)
        text(draw, left, 310, "Rows cleared", 29, art.MUTED)
        text(draw, left, 397, str(game["rows"]), 88, color)
        text(draw, left, 538, "Pieces placed", 29, art.MUTED)
        text(draw, left, 615, str(game["ending_pile"]["pieces_placed"]), 59)
    yield image, 75


def render(path):
    sources = [HERE / f"u-{role}.tar.xz" for role in ("selected", "trial")]
    cameras = [recording(source) for source in sources]
    result = verify(*cameras)
    scenes = (redraw(cameras[0]), shifts(cameras, result), follow(cameras, result),
              finish(cameras, sources, result))
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        output = Path(folder) / path.name
        count = art.encode(output, scenes)
        output.replace(path)
    print(json.dumps(dict(
        file=path.name, title=TITLE, sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
        width=art.SIZE[0], height=art.SIZE[1], fps=art.FPS, frames=count, duration_s=count / art.FPS,
        codec="h264", sources={p.name: sha256(p.read_bytes()).hexdigest() for p in sources},
        decision=DECISION, first_shift=result["first_shift"], second_shift=result["second_shift"],
        selected_waits=result["selected_waits"], selected_resume=result["selected_resume"],
        wait_s=(result["selected_resume"] - DECISION) / art.FPS, clear_frame=result["clear_frame"],
        placed_frame=result["clear"]["piece_frame"], clear_row_from_top=result["rows"][0] + 1,
        clear_s=(result["clear_frame"] - DECISION) / art.FPS,
    ), indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    if not __debug__:
        cli.error("Enable assertions to verify the recorded pictures and inputs.")
    render(cli.parse_args().path)
