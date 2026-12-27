"""Cut board E's first missed bar and both players' last 47 seconds from the original cameras."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from typing import NamedTuple

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
FIRST = HERE.parent / "first-shift"
sys.path.insert(0, str(FIRST))
from shift_film import art, contents, history, read
from compare import row_times
from score import score
sys.path.insert(0, str(HERE.parent / "early-reveal"))
from visibility import read_board, same_color

SIZE = 1440, 810
INK, WHITE, MUTED, RULE = "#09151f", "#f6f8f5", "#b3c6d2", "#354a56"
GOLD, MINT = art.GOLD, art.MINT
DECISION = 2652
CLEAR = DECISION - 3


class Camera(NamedTuple):
    files: dict
    timeline: dict
    turns: dict
    rows: list
    pieces: int

    def picture(self, tick):
        return art.crop(self.files, self.timeline[tick])

    def cells(self, tick):
        return read_board(self.files[f"pictures/{self.timeline[tick]}.jpg"])


def camera(path, package):
    salt = read(FIRST / "protocol.json")["boards"]["e"]["salt"]
    game = score(path, package["notebook"], salt)
    assert game["source"] == package["agent"] and not game["failures"]
    assert game["terminal"] is None and game["ending_pile"]
    assert any(e["frame"] == CLEAR and e["rows"] == [19] for e in game["clears"])
    files = contents(path)
    turns = {t["frame"]: t for t in map(json.loads, files["turns.jsonl"].splitlines())}
    return Camera(files, history(files), turns, row_times(game), game["ending_pile"]["pieces_placed"])


def check(old, new):
    assert all(old.timeline[t] == new.timeline[t] for t in range(1, DECISION + 1))
    assert all(old.turns[t][k] == new.turns[t][k]
               for t in range(4, DECISION, 4) for k in ("tool", "params"))
    assert old.turns[DECISION - 4]["key"] == "ArrowDown"
    assert old.turns[DECISION]["tool"] == "skip" and new.turns[DECISION]["key"] == "ArrowUp"

    # Remove the full bottom row and compare each of the four pictures with that exact pile.
    previous = old.cells(CLEAR - 1)
    assert all((19, col) in previous for col in range(10))
    pile = {(r + 1, c): color for (r, c), color in previous.items() if r < 19}
    for tick in range(CLEAR, DECISION + 1):
        cells = old.cells(tick)
        row = 0 if tick < DECISION else 1
        assert cells.keys() == pile.keys() | {(row, col) for col in range(3, 7)}
        assert all(same_color([color, cells[pos]]) for pos, color in pile.items())
        assert all(same_color([(0, 255, 255), cells[row, col]]) for col in range(3, 7))

    # A recorded command alone does not show the bar turning.
    for tick in range(DECISION + 1, DECISION + 13):
        cells = new.cells(tick)
        if not pile.keys() <= cells.keys():
            raise ValueError("Lost the cleared pile before the rotation")
        bar = cells.keys() - pile.keys()
        if len(bar) == 4 and len({col for _, col in bar}) == 1:
            assert max(r for r, _ in bar) - min(r for r, _ in bar) == 3
            assert all(same_color([(0, 255, 255), cells[pos]]) for pos in bar)
            break
    else:
        raise ValueError("The recorded bar did not turn upright")
    resume = next(t for t in sorted(old.turns) if t > DECISION and old.turns[t]["tool"] != "skip")
    assert old.turns[resume]["key"]
    return tick, resume


def text(pen, x, y, value, size, color=WHITE, anchor="lm", bold=True):
    style = dict(font=art.font(size, bold), anchor=anchor)
    left, top, right, bottom = pen.textbbox((x, y), value, **style)
    assert left >= 0 and top >= 0 and right < SIZE[0] and bottom < SIZE[1], value
    pen.text((x, y), value, fill=color, **style)


def canvas(stamp):
    page = Image.new("RGB", SIZE, INK)
    pen = ImageDraw.Draw(page)
    text(pen, 48, 43, "SDCP    /    FALLING BLOCKS", 24, MINT)
    text(pen, 1392, 43, stamp, 24, MUTED, "rm")
    pen.line((48, 78, 1392, 78), RULE, 2)
    return page, pen


def detail(page, source, x, y, start, rows, width):
    strip = source.crop((2, 2 + start * 32, 322, 2 + (start + rows) * 32))
    page.paste(strip.resize((width, round(width * rows / 10)), Image.Resampling.NEAREST), (x, y))


def opening(old, resume):
    pause = (resume - DECISION) / 20
    for tick in range(2632, CLEAR + 1):
        speed = "FREEZE FRAME" if tick >= CLEAR - 1 else "SLOW MOTION"
        page, pen = canvas(f"PRACTICE BOARD E     /     {speed}     /     {art.clock(tick)}")
        text(pen, 46, 201, "I cleared a row.", 65)
        text(pen, 46, 283, "Then I took a break.", 65)
        text(pen, 48, 410, "SDCP kept looking for blocks", 36, MUTED, bold=False)
        text(pen, 48, 457, "that had disappeared.", 36, MUTED, bold=False)
        text(pen, 44, 621, f"{pause:.1f} seconds", 85, GOLD)
        text(pen, 48, 709, "without pressing a key", 36)
        text(pen, 752, 151, "Bottom of the board", 31)
        detail(page, old.picture(tick), 752, 195, 11, 9, 640)
        if tick == CLEAR - 1:
            pen.rectangle((747, 702, 1396, 775), outline=GOLD, width=4)
        yield page, {CLEAR - 1: 14, CLEAR: 19}.get(tick, 2)


def contact_sheet(old):
    for latest in (True, False):
        page, pen = canvas("FOUR PICTURES     /     50 ms APART")
        title = "By decision time, the top row was empty." if latest else "One picture earlier, there it was."
        text(pen, 46, 149, title, 56)
        for i, tick in enumerate(range(CLEAR, DECISION + 1)):
            x = 48 + 342 * i
            board = old.picture(tick)
            text(pen, x + 158, 253, art.clock(tick), 32, WHITE, "mm")
            detail(page, board, x, 296, 0, 5, 316)
            detail(page, board, x, 470, 15, 5, 316)
            if tick == (DECISION if latest else DECISION - 1):
                pen.rounded_rectangle((x - 7, 289, x + 322, 634), 8,
                                      outline=GOLD if latest else MINT, width=4)
        line = ("SDCP looked for the new bar at the top. It had already dropped a row." if latest else
                "Now SDCP checks where the blocks landed and follows the bar down one row.")
        text(pen, 48, 711, line, 33, WHITE, bold=False)
        yield page, 37


def rotation(old, new, upright):
    for tick in range(DECISION, upright + 1):
        paused = tick in (DECISION, upright)
        speed = "FREEZE FRAME" if paused else "SLOW MOTION"
        page, pen = canvas(speed + "     /     " + art.clock(tick))
        text(pen, 46, 148, "The first move after the row clears", 58)
        for x, cam, label, color in (
            (48, old, "Previous SDCP waits", GOLD), (732, new, "Revised SDCP rotates", MINT),
        ):
            text(pen, x, 252, label, 35, color)
            detail(page, cam.picture(tick), x, 304, 0, 7, 660)
        yield page, 18 if paused else 2


def finish(old, new, upright, resume):
    # Eight 20 Hz camera ticks per 10 Hz output frame. Resume on the same clock
    # after the close-up and hold the first returning keypress separately.
    last = max(old.timeline)
    assert last == max(new.timeline) and (last - resume) % 8 == 0
    assert (resume - DECISION) % 8 == 0 and upright <= DECISION + 8
    for tick in range(DECISION + 8, last + 1, 8):
        final = tick == last
        if final:
            title = f"On board E, the revised player cleared {len(new.rows) - len(old.rows)} more rows."
            stamp = "THREE-MINUTE GAME     /     FINAL PICTURES"
        elif tick == resume:
            title = f"After {(resume - DECISION) / 20:.1f} seconds, the previous player moves again."
            stamp = "FREEZE FRAME"
        else:
            title = f"{(tick - DECISION) / 20:.1f} seconds since the first wait"
            stamp = "BOTH RUNS AT 4×"
        page, pen = canvas(stamp + "     /     " + art.clock(tick))
        text(pen, 48, 130, title, 38)
        for x, cam, label, color in (
            (48, old, "Previous SDCP", GOLD), (732, new, "Revised SDCP", MINT),
        ):
            page.paste(cam.picture(tick), (x, 157))
            left = x + 356
            text(pen, left, 215, label, 36, color)
            count = sum(DECISION <= t <= tick and turn["tool"] != "skip"
                        for t, turn in cam.turns.items())
            text(pen, left, 343, "Pieces placed" if final else "Turns with input", 30, MUTED)
            text(pen, left - 3, 428, str(cam.pieces if final else count), 85)
            text(pen, left, 588, "Rows cleared", 30, MUTED)
            text(pen, left - 3, 690, str(bisect_right(cam.rows, tick)), 110, color)
        yield page, {last: 38, resume: 20}.get(tick, 1)


def render(path):
    old = camera(HERE / "e-selected.tar.xz", read(HERE.parents[1] / "maze-reserves/common-step/package.json"))
    new = camera(HERE / "e-trial.tar.xz", read(HERE / "package.json"))
    upright, resume = check(old, new)
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1440x810",
           "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
           "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    count = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for sequence in (opening(old, resume), contact_sheet(old), rotation(old, new, upright),
                         finish(old, new, upright, resume)):
            for image, duration in sequence:
                raw = image.tobytes()
                for _ in range(duration):
                    encoder.stdin.write(raw)
                count += duration
    if encoder.returncode:
        raise RuntimeError("Could not encode replay")
    print(count, count / 10, sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    if not __debug__:
        cli.error("Enable assertions to verify the cameras.")
    render(cli.parse_args().path)
