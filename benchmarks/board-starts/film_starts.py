"""Rebuild the four synchronized board openings from retained SDK cameras.

python3 -B film_starts.py STUDY SITE_FONTS starts.mp4

STUDY contains freeze.json, comparison.json and pairs/{walk,columns,field,discs}-{parent,trial}.
SITE_FONTS is the public site's fonts directory. Requires Pillow and FFmpeg with libx264.
The crops come from the original 20 Hz JPEGs. Each panel uses the same frame number.
"""
from argparse import ArgumentParser, RawDescriptionHelpFormatter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps


FREEZE = "04908f312bf6eb930c9c48a4c87bc0b62ca1e907206d69a1ed4ec241a4a8351e"
FPS = 20
SIZE = (952, 1080)
SIDE = 418
INK, SUB, BLUE = "#172e47", "#425b72", "#174dc9"
GAMES = {
    "walk": ("Sokoban", (248, 54, 864, 746)),
    "columns": ("Four in a row", (254, 184, 646, 542)),
    "field": ("Minesweeper", (200, 130, 700, 630)),
    "discs": ("Reversi", (241, 99, 659, 517)),
}
LICENSE = """MIT License

Sokoban — Copyright (c) 2021 Tania Rascia
Four in a row — Copyright (c) 2017 Marco Melilli
Minesweeper — Copyright (c) 2020 Faisal Akhtar
Othello — Copyright (c) 2021 trineutron

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""


def load_camera(folder, case, card, role):
    def checked(name):
        raw = (folder / name).read_bytes()
        assert sha256(raw).hexdigest() == card["evidence"][name]
        return raw

    packets = json.loads(checked("pictures.json"))
    turns = list(map(json.loads, checked("turns.jsonl").splitlines()))
    assert len(packets) == len(turns) == card["steps"] == case["seconds"] * 5 - 1
    frames = {}
    for packet, turn in zip(packets, turns, strict=True):
        frame = turn["frame"]
        assert frame == packet["frame"] == len(frames) + 4 and len(packet["recent"]) == 4
        for seconds, key in packet["recent"]:
            tick = len(frames) + 1
            assert seconds == tick / FPS
            frames[tick] = key
        assert frames[frame] == turn["image_sha256"] == packet["image"]
    assert frames[1] == card["first"] and len(frames) == card["pictures"]
    assert case["seed"] == card["seed"] and card["receipts"] == len(turns) - 1
    if role == "parent":
        assert all(turn["tool"] == "skip" for turn in turns)
        assert len(set(frames.values())) == 1
    else:
        start = card["start"]
        request = turns[start // 4 - 1]
        assert request["tool"] == "press_key" and request["params"]["key"] == case["key"]
        ack = turns[start // 4]["previous"]
        assert ack["ok"] and ack["tool"] == "press_key" and ack["frame"] == start + 4
        assert not any(ack.get(k) for k in ("notice", "dropped", "replaced", "error"))
        result = card["outcome"]
        assert start < ack["run_frame"] == card["applied"] < result["first_board"] <= card["first_move"]
        assert result["passed"] and result["verified"] > 0
        assert frames[result["first_board"]] == result["opening"]
        for action in result.get("history", result.get("actions", [])):
            assert frames[action["frame"]] == action.get("image", action.get("after"))
    return frames


def load(study):
    frozen = (study / "freeze.json").read_bytes()
    assert sha256(frozen).hexdigest() == FREEZE
    plan = json.loads(frozen)
    cases = plan["cases"]
    report = json.loads((study / "comparison.json").read_bytes())
    assert report["passed"] and report["freeze_sha256"] == FREEZE
    cameras = {}
    for name in GAMES:
        pair = report["games"][name]
        for role in ("parent", "trial"):
            assert pair[role]["notebook"] == plan["notebooks"][role]
            folder = study / "pairs" / (name + "-" + role)
            frames = load_camera(folder, cases[name], pair[role], role)
            cameras[name, role] = folder, frames
        start = pair["trial"]["start"]
        assert all(cameras[name, "parent"][1][t] == cameras[name, "trial"][1][t]
                   for t in range(1, start + 1))
    return cases, report["games"], cameras


@lru_cache(maxsize=12)
def crop(path, viewport, box):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == path.stem
    with Image.open(BytesIO(raw)) as source:
        assert source.size == viewport
        if box is None:
            width, height = viewport
            half = round(width * .35)
            x, y = width // 2, height // 2
            box = x - half, y - half, x + half, y + half
        picture = source.crop(box).convert("RGB")
        return ImageOps.pad(picture, (SIDE, SIDE), Image.Resampling.LANCZOS, color=picture.getpixel((0, 0)))


def status(name, result, tick):
    if name == "walk":
        actions = [a for a in result["actions"] if a["frame"] <= tick]
        if not actions:
            return ""
        return f'{actions[-1]["parked"]} of {result["crates"]} parked'
    if name == "field":
        end = result["terminal"]
        if end and tick >= end["frame"] and end["heading"] == "loss":
            return "Hit a mine"
        actions = [a for a in result["actions"] if a["frame"] <= tick]
        if not actions:
            return ""
        count = actions[-1]["revealed"]
        return f"{count} safe " + ("square" if count == 1 else "squares")
    count = sum("request" in m and m["frame"] <= tick for m in result["history"])
    if not count:
        return ""
    if name == "columns":
        return f"{count} red " + ("drop" if count == 1 else "drops")
    return f"{count} black " + ("move" if count == 1 else "moves")


def timeline(games):
    # Show the previous player through the last shared camera frame. Cut back
    # to the revised player's start, then sample alternate ticks at double speed.
    end = min(games[name]["parent"]["steps"] for name in GAMES) * 4
    for tick in range(end - 2 * FPS + 1, end + 1):
        yield "parent", tick, 1
    starts = {games[name]["trial"]["start"] for name in GAMES}
    start, = starts
    yield "trial", start, 34
    for tick in range(start + 2, end, 2):
        yield "trial", tick, 1
    yield "trial", end, 56


def layout(fonts, cases, games, cameras):
    def font(family, size):
        return ImageFont.truetype(str(fonts / (family + ".ttf")), size)

    title = font("dm-sans-bold", 42)
    timer = font("barlow-semibold", 44)
    label = font("dm-sans-bold", 28)
    note = font("dm-sans", 23)
    value = font("barlow-semibold", 27)
    canvas = Image.new("RGB", SIZE, "white")
    draw = ImageDraw.Draw(canvas)
    draw.line((40, 110, 912, 110), fill="#cbd6e1", width=2)
    corners = {}
    for i, (name, (nameplate, _)) in enumerate(GAMES.items()):
        x, y = 40 + (i % 2) * 454, 163 + (i // 2) * 469
        corners[name] = x, y
        draw.text((x, y - 17), nameplate, font=label, fill=INK, anchor="ls")

    def panel(role, tick, hold):
        frame = canvas.copy()
        draw = ImageDraw.Draw(frame)
        earlier = role == "parent"
        heading = "Earlier player" if earlier else "Revised player"
        opened = sum(tick >= games[name]["trial"]["outcome"]["first_board"] for name in GAMES)
        caption = "All four games stayed on the start screen."
        if not earlier:
            caption = "One keypress for each prompt." if not opened else f"{opened} of 4 games started."
        draw.text((39, 55), heading, fill=INK if earlier else BLUE, font=title, anchor="ls")
        draw.text((40, 90), caption, fill=SUB, font=note, anchor="ls")
        draw.text((912, 55), f"{tick / FPS:.2f} s", fill=INK, font=timer, anchor="rs")
        clock = "Game time" if earlier or hold else "Game time · 2× speed"
        draw.text((912, 90), clock, fill=SUB, font=note, anchor="rs")
        for name, (x, y) in corners.items():
            folder, frames = cameras[name, role]
            path = folder / "pictures" / (frames[tick] + ".jpg")
            result = games[name]["trial"]["outcome"]
            board = not earlier and tick >= result["first_board"]
            image = crop(path, tuple(cases[name]["viewport"]), GAMES[name][1] if board else None)
            frame.paste(image, (x, y))
            if not earlier:
                text = status(name, result, tick) if board else cases[name]["key"] + " pressed"
                draw.text((x + SIDE, y - 17), text, fill=BLUE, font=value, anchor="rs")
        return frame

    return panel


def render(study, fonts, output):
    cases, games, cameras = load(study)
    panel = layout(fonts, cases, games, cameras)
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", "-metadata", "comment=" + LICENSE, str(output)]
    total = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for role, tick, repeats in timeline(games):
            data = panel(role, tick, repeats > 1).tobytes()
            for _ in range(repeats):
                encoder.stdin.write(data)
            total += repeats
    if encoder.returncode:
        raise SystemExit(encoder.returncode)
    return dict(frames=total, seconds=total / FPS, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for field in ("study", "fonts", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.study, args.fonts, args.output)))
