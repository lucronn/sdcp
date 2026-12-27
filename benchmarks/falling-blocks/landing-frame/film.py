"""Replay the missing square and time the next piece in two board I recordings."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw
from measure_entry import entry, recording
from visibility import same_color

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "first-shift"))
from shift_film import art

SIZE = 1440, 810
FPS = 20
DECISION = 388
INK, WHITE, MUTED, RULE = "#09151f", "#f6f8f5", "#b3c6d2", "#354a56"
GOLD, MINT = art.GOLD, art.MINT
PLAYERS = (("Selected player", "Wait", GOLD), ("Trial player", "Press Down once", MINT))


def verify(selected, trial):
    """Verify the shared opening, highlighted cells and first different action."""
    assert selected.seed == trial.seed == 2529107966
    assert all(selected.timeline[t] == trial.timeline[t] for t in range(1, DECISION + 1))
    decision = DECISION // 4 - 1
    for a, b in zip(selected.turns[:decision], trial.turns[:decision], strict=True):
        assert (a["tool"], a["params"]) == (b["tool"], b["params"])

    landed = selected.board_at(383)
    square = landed.keys() - selected.board_at(384).keys()
    assert square == {(row, col) for row in (18, 19) for col in (7, 8)}
    assert same_color([(255, 255, 0), *(landed[p] for p in square)])
    assert all(selected.timeline[t] == selected.timeline[DECISION] for t in range(385, DECISION))
    assert same_color([(0, 0, 255), selected.board_at(DECISION)[0, 3]])

    reveals = []
    for camera, role in ((selected, "selected"), (trial, "trial")):
        event = entry(camera, DECISION)
        assert event["role"] == role and event["receipt_frame"] == DECISION + 4
        assert event["strip_columns"] == [3, 4, 5] and event["clears"] == 0
        assert event["piece_row_column"] == [[0, 3], [1, 3], [1, 4], [1, 5]]
        reveals.append(event["full_frame"])
    assert DECISION < reveals[1] < reveals[0] == 420
    return reveals


def text(draw, x, y, value, size, color=WHITE, anchor="lm", bold=True):
    style = dict(font=art.font(size, bold), anchor=anchor)
    left, top, right, bottom = draw.textbbox((x, y), value, **style)
    assert 0 <= left < right < SIZE[0] and 0 <= top < bottom < SIZE[1], value
    draw.text((x, y), value, fill=color, **style)


def stamp(tick):
    return f"FRAME {tick}    /    {tick / FPS:.2f} s"


def page(label):
    image = Image.new("RGB", SIZE, INK)
    draw = ImageDraw.Draw(image)
    text(draw, 48, 43, "SDCP    /    FALLING BLOCKS    /    PRACTICE BOARD I", 23, MINT)
    text(draw, 1392, 43, label, 23, MUTED, "rm")
    draw.line((48, 78, 1392, 78), RULE, 2)
    return image, draw


def court(image, camera, tick, x, y, start, rows, cell):
    key = camera.timeline[tick]
    board = art.crop({f"pictures/{key}.jpg": camera.pictures[key]}, key)
    detail = board.crop((2, 2 + start * 32, 322, 2 + (start + rows) * 32))
    image.paste(detail.resize((10 * cell, rows * cell), Image.Resampling.NEAREST), (x, y))


def opening(camera):
    for tick in range(358, 385):
        paused = tick in (383, 384)
        speed = "PAUSED" if paused else "HALF SPEED"
        image, draw = page(f"{speed}    /    {stamp(tick)}")
        court(image, camera, tick, 732, 110, 10, 10, 66)
        text(draw, 46, 247, "Watch the", 77)
        text(draw, 46, 335, "yellow square.", 77, GOLD)
        text(draw, 48, 511, "Every 200 ms, the player gets", 36, MUTED, bold=False)
        text(draw, 48, 560, "four pictures of the board.", 36, MUTED, bold=False)
        if paused:
            draw.rounded_rectangle((1188, 632, 1332, 775), 7, outline=WHITE, width=4)
        yield image, 22 if paused else 2


def disappearance(camera):
    image, draw = page("BOTTOM OF THE BOARD")
    text(draw, 46, 156, "The square vanishes for 50 ms.", 62)
    for x, tick, title in ((48, 383, "Four new cells"), (505, 384, "Old pile only"),
                           (962, 385, "Four cells return")):
        color = GOLD if tick == 384 else WHITE
        text(draw, x, 269, stamp(tick), 26, MUTED)
        court(image, camera, tick, x, 310, 15, 5, 43)
        draw.rounded_rectangle((x + 296, 434, x + 391, 529), 6, outline=color, width=3)
        text(draw, x, 579, title, 37, color)
    draw.line((48, 654, 1392, 654), RULE, 2)
    text(draw, 48, 722, "Both players wait at frame 384. The trial remembers the landing in frame 383.",
         34, bold=False)
    yield image, 88


def confirmation(camera):
    image, draw = page("NEXT DECISION    /    " + stamp(DECISION))
    text(draw, 46, 156, "The trial confirms the landing.", 62)
    for x, title, row in ((48, "The pile matches frame 383", 15), (732, "Three blue cells at the top", 0)):
        text(draw, x, 264, title, 33, MUTED)
        court(image, camera, DECISION, x, 309, row, 5, 66)
    draw.rounded_rectangle((504, 501, 648, 644), 7, outline=WHITE, width=4)
    text(draw, 48, 722, "How soon can each player see the fourth blue cell?", 36)
    yield image, 75


def race(cameras, reveals):
    """Advance both courts together. Stop only the timers at first full visibility."""
    last, first = reveals
    for tick in range(DECISION, last + 1):
        pause = {DECISION: 44, first: 34, last: 22}.get(tick)
        speed = "PAUSED" if pause else "QUARTER SPEED"
        image, draw = page(f"{speed}    /    {stamp(tick)}")
        for camera, full, player, x, side in zip(cameras, reveals, PLAYERS, (378, 742), (48, 1102)):
            name, action, color = player
            court(image, camera, tick, x, 124, 0, 20, 32)
            text(draw, side, 178, name, 34, color)
            text(draw, side, 245, "At frame 388", 26, MUTED)
            text(draw, side, 291, action, 33)
            elapsed = min(tick, full) - DECISION
            text(draw, side, 466, f"{elapsed / FPS:.2f} s", 76, color)
            draw.rectangle((side, 536, side + 285, 543), RULE)
            if elapsed:
                draw.rectangle((side, 536, side + 285 * elapsed / (last - DECISION), 543), color)
            if tick < full:
                text(draw, side, 610, "Three cells visible", 30)
            else:
                text(draw, side, 610, "All four visible", 30)
                text(draw, side, 656, f"at frame {full}", 28, MUTED)
            if tick == full:
                draw.rounded_rectangle((x + 90, 118, x + 198, 194), 6, outline=color, width=3)
        yield image, pause or 4


def finish(cameras, reveals):
    image, draw = page("FIRST FULL VIEW IN EACH RECORDING")
    lead = (reveals[0] - reveals[1]) / FPS
    text(draw, 46, 156, f"The fourth cell appeared {lead:.2f} s sooner.", 59)
    for camera, tick, player, x in zip(cameras, reveals, PLAYERS, (48, 732)):
        name, _, color = player
        text(draw, x, 262, name, 34, color)
        text(draw, x + 660, 262, stamp(tick), 24, MUTED, "rm")
        court(image, camera, tick, x, 309, 0, 4, 66)
        draw.rounded_rectangle((x + 193, 304, x + 269, 380), 7, outline=WHITE, width=4)
        text(draw, x, 683, f"{(tick - DECISION) / FPS:.2f} s", 70, color)
        text(draw, x + 246, 689, "after frame 388", 32, MUTED, bold=False)
    yield image, 86


def encode(path, scenes):
    cmd = ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
           "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    count = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for scene in scenes:
            for image, duration in scene:
                raw = image.tobytes()
                for _ in range(duration):
                    encoder.stdin.write(raw)
                count += duration
    if encoder.returncode:
        raise RuntimeError("Could not encode the paired replay")
    return count


def render(path):
    sources = [HERE / f"i-{role}.tar.xz" for role in ("selected", "trial")]
    cameras = [recording(source) for source in sources]
    reveals = verify(*cameras)
    scenes = (opening(cameras[0]), disappearance(cameras[0]), confirmation(cameras[0]),
              race(cameras, reveals), finish(cameras, reveals))
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        output = Path(folder) / path.name
        count = encode(output, scenes)
        output.replace(path)
    print(json.dumps(dict(
        file=path.name, sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
        width=SIZE[0], height=SIZE[1], fps=FPS, frames=count, duration_s=count / FPS, codec="h264",
        sources={p.name: sha256(p.read_bytes()).hexdigest() for p in sources},
        decision=DECISION, selected_full=reveals[0], trial_full=reveals[1],
        selected_s=(reveals[0] - DECISION) / FPS, trial_s=(reveals[1] - DECISION) / FPS,
        saved_s=(reveals[0] - reveals[1]) / FPS,
    ), indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    if not __debug__:
        cli.error("Enable assertions to check the recorded pictures and inputs.")
    render(cli.parse_args().path)
