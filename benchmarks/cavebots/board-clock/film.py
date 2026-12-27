"""Compare two consecutive July digs using the original pictures and measured JPEG rows."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
JULY = json.loads((HERE / "cameras.json").read_bytes())["july-trial"]
font = lru_cache(maxsize=24)(run_path(str(HERE.parent / "sampled-block-votes/film.py"))["font"])
BG, PANEL, INK, SOFT = "#091723", "#132838", "#f8f7ef", "#bbccd6"
GOLD, MINT = "#ffbf71", "#7ef6cb"
FPS = 10


def camera(game):
    photos = (game / "pictures.json").read_bytes()
    log = (game / "turns.jsonl").read_bytes()
    assert sha256(photos).hexdigest() == JULY["pictures.json"]
    assert sha256(log).hexdigest() == JULY["turns.jsonl"]
    keys = {round(t * 20): key for row in json.loads(photos) for t, key in row["recent"]}
    turns = {row["frame"]: row for row in map(json.loads, log.splitlines())}
    for start, end, stone in ((132, 148, 3), (148, 188, 4)):
        outcome = turns[end]["dig_outcome"]
        assert turns[start]["dig_click"]["stone"] == stone
        assert outcome["outcome"] == "excavated" and outcome["click_frame"] == start
        assert outcome["pictures"][-1]["stone"] == stone + 1
        assert all(keys[p["frame"]] == p["sha256"] for p in outcome["pictures"])
    assert turns[140]["tool"] == "skip" and turns[188]["tool"] == "click"
    shots = {}
    for frame in range(132, 189):
        key = keys[frame]
        data = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        if frame in turns:
            assert turns[frame]["image_sha256"] == key
        shots[frame] = data
    return shots, turns


def checks(selected, trial):
    traces = [json.loads(path.read_bytes()) for path in (selected, trial)]
    assert traces[0]["evidence"] == traces[1]["evidence"]
    assert all(t["turns"] == 449 and t["inputs"] == JULY for t in traces)
    digs = [{event["frame"]: event for event in t["digs"]} for t in traces]
    early = [d[140] for d in digs]
    late = [d[188] for d in digs]
    for event in early + late:
        assert len(event["bands"]) == event["decodes"]
        count = 0
        for spans in event["bands"]:
            previous = 0
            for top, end in spans:
                assert previous <= top < end <= 450
                count += end - top
                previous = end
        assert count == event["rows"]
    assert all(d["age"] == 8 and d["distance"] == 32 and not d["board"] for d in early)
    assert all(d["age"] == 40 and d["distance"] == 128 and d["board"] for d in late)
    assert [(d["first"], d["decodes"]) for d in early] == [("packed", 1), ("bands", 1)]
    assert [(d["first"], d["decodes"]) for d in late] == [("resource", 2), ("packed", 1)]
    assert early[0]["rows"] > early[1]["rows"] and late[0]["bands"][1] == late[1]["bands"][0]
    return early, late


def text(draw, x, y, label, size, fill=INK, bold=True, anchor="lm"):
    face = font(size, bold)
    left, top, right, bottom = draw.textbbox((x, y), label, font=face, anchor=anchor)
    assert 0 <= left < right <= 1400 and 0 < top < bottom < 810, label
    draw.text((x, y), label, font=face, fill=fill, anchor=anchor)


def page(frame, title, subtitle, mode):
    sheet = Image.new("RGB", (1440, 810), BG)
    draw = ImageDraw.Draw(sheet)
    text(draw, 48, 43, "SDCP     /     CAVEBOTS", 24, MINT)
    text(draw, 1392, 43, f"JULY PRACTICE     /     {mode}     /     {frame/20:.2f} s", 23, SOFT, anchor="rm")
    draw.line((48, 76, 1392, 76), fill="#385264", width=2)
    text(draw, 46, 129, title, 53)
    text(draw, 48, 191, subtitle, 30, SOFT, False)
    return sheet, draw


def close_up(shots, turns, tick, click, title, subtitle, *, motion=False, target=None):
    sheet, draw = page(tick, title, subtitle, "SLOW MOTION" if motion else "FREEZE FRAME")
    left, top = 228, 252
    with Image.open(BytesIO(shots[tick])) as source:
        assert source.size == (1600, 900)
        focus = source.crop((left, top, left + 800, top + 450))
        view = focus.resize((960, 540), Image.Resampling.LANCZOS)
    sheet.paste(view, (48, 228))
    point = turns[target or click]["params"]
    x = 48 + round((point["x"] - left) * 1.2)
    y = 228 + round((point["y"] - top) * 1.2)
    box = (x-37, y-37, x+37, y+37)
    draw.rounded_rectangle(box, 7, outline=BG, width=7)
    draw.rounded_rectangle(box, 7, outline=MINT if target else GOLD, width=4)
    draw.rectangle((1032, 228, 1391, 767), fill=PANEL)
    for offset, frame, label in ((0, click, "At the click"), (210, tick, "Current picture")):
        text(draw, 1053, 276+offset, label, 29, SOFT)
        with Image.open(BytesIO(shots[frame])) as photo:
            stone = photo.crop((1078, 819, 1290, 887))
            sheet.paste(stone.resize((318, 102), Image.Resampling.LANCZOS), (1053, 315+offset))
    draw.line((1053, 664, 1371, 664), fill="#385264", width=2)
    text(draw, 1053, 713, f"+{(tick-click)/20:.2f} s", 43, MINT)
    return sheet


def compare(jpeg, events, title, subtitle, *, second=False):
    sheet, draw = page(events[0]["frame"], title, subtitle, "JPEG ROWS")
    with Image.open(BytesIO(jpeg)) as raw:
        raw.draft("RGB", (480, 270))
        assert raw.size == (800, 450)
        source = raw.convert("RGB")
    dark = Image.blend(source, Image.new("RGB", source.size, BG), .88)
    for i, (name, color) in enumerate((("Current SDCP", GOLD), ("Trial SDCP", MINT))):
        bands = events[i]["bands"]
        passes = len(bands) if second else 1
        count = sum(end - first for spans in bands[:passes] for first, end in spans)
        # Keep the current pass in place. Each interval uses reduced JPEG coordinates.
        masked = dark.copy()
        for first, end in bands[passes-1]:
            masked.paste(source.crop((0, first, 800, end)), (0, first))
        x = 48 + i*684
        draw.rectangle((x, 228, x+659, 767), fill=PANEL)
        text(draw, x+20, 268, name, 31, color)
        text(draw, x+640, 268, f"Read {passes} of {len(bands)}", 26, SOFT, anchor="rm")
        sheet.paste(masked.resize((660, 371), Image.Resampling.LANCZOS), (x, 306))
        text(draw, x+20, 719, f"{count} rows", 44, color)
        label = "across both reads" if passes == 2 else "in one read"
        text(draw, x+640, 719, label, 27, INK, False, "rm")
    return sheet


def scenes(shots, turns, early, late):
    for tick in range(132, 140):
        yield close_up(shots, turns, tick, 132, "How much of a picture does it take to wait?",
                       "The robot is digging the marked block. Watch the stone count.", motion=True), 3
    yield close_up(shots, turns, 140, 132, "The counter still says 3. Both players wait.",
                   "The block is still there. The trial can skip the rest of the board."), 32
    saved = early[0]["rows"] - early[1]["rows"]
    yield compare(shots[140], early, f"I read {saved} extra rows to do nothing.",
                  "Bright strips show which of the picture’s 450 rows each version asked for."), 43
    for tick in range(141, 149):
        hold = 2 if tick < 148 else 16
        yield close_up(shots, turns, tick, 132, "Watch the block disappear.",
                       "SDCP checks that the block is gone and the stone count has risen.", motion=tick < 148), hold
    for tick in range(148, 188):
        yield close_up(shots, turns, tick, 148, "The next dig is four blocks away.",
                       "Here the trial gets the board ready two seconds after the click.", motion=True), 1
    yield close_up(shots, turns, 188, 148, "Stone went from 4 to 5.",
                   "Both versions need the board now."), 22
    yield compare(shots[188], late, "The current player only asked for the counters.",
                  "The trial asked for the board rows at the same time."), 36
    yield compare(shots[188], late, "So I opened the same picture twice.",
                  "On the left, a second read gets the missing rows. The trial already has them.", second=True), 38
    total = saved + late[0]["rows"] - late[1]["rows"]
    yield close_up(shots, turns, 188, 148, "Both players chose this block.",
                   f"Across these two checks, the trial saved one JPEG read and {total} rows.",
                   target=188), 32


def render(game, selected, trial, output):
    shots, turns = camera(game)
    early, late = checks(selected, trial)
    output.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(output)]
    frames = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for slide, hold in scenes(shots, turns, early, late):
            data = slide.tobytes()
            for _ in range(hold):
                encoder.stdin.write(data)
            frames += hold
    if encoder.returncode:
        raise RuntimeError("Could not encode the comparison")
    return dict(first=132, last=188, checks=[140, 188], seconds=frames/FPS, fps=FPS,
                rows=[[row["rows"] for row in pair] for pair in (early, late)],
                sha256=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("game", "selected", "trial", "output"):
        cli.add_argument(key, type=Path)
    if not __debug__:
        cli.error("Enable assertions to verify the recording")
    print(json.dumps(render(**vars(cli.parse_args())), indent=2))
