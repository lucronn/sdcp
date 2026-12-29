"""Show the four pairs of recorded button starts on synchronized game clocks.

python -I -B film.py LAB SITE_FONTS buttons.mp4

LAB contains freeze.json, comparison.json and the extracted pairs directory.
Use Pillow, the public site's TTF files and FFmpeg with libx264. Both sides use
the same 20 Hz camera index. Hold the click, first board and final frame.
"""
from argparse import ArgumentParser, RawDescriptionHelpFormatter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps


FREEZE = "d9543daa0e7243b388244a2ac7d30836560211469234be2d1f541314320e1b42"
FPS = 20
SIZE, SIDE = (1280, 990), 580
INK, MUTED, BLUE, GREEN = "#11263f", "#445b72", "#1e50be", "#067058"
PANELS = {"parent": (42, "Previous player", INK), "trial": (658, "Revised player", BLUE)}
# The title cards show the same central area on both sides. Once the board
# appears, use the playing area of each game's fixed practice camera.
GAMES = {
    "walk": ("Sokoban", "Tania Rascia", (248, 54, 864, 746), 2,
             "My player knew how to push crates. The Play button had it stumped."),
    "columns": ("Four in a row", "Marco Melilli", (221, 122, 679, 580), 1,
                "The player checks that the click landed and the board appeared."),
    "field": ("Minesweeper", "Faisal Akhtar", (170, 120, 730, 680), 4,
              "I moved Start to the lower left. The player looks for the word on screen."),
    "discs": ("Reversi", "trineutron", (241, 99, 659, 517), 4,
              "I kept the same strategy. This time black gets to play."),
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


def checked(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Changed recording: {path}")
    return raw


def camera(folder, case, card, role):
    records = card["evidence"]
    packets = json.loads(checked(folder / "pictures.json", records["pictures.json"]))
    turns = list(map(json.loads, checked(folder / "turns.jsonl", records["turns.jsonl"]).splitlines()))
    assert len(packets) == len(turns) == card["steps"] == case["seconds"] * 5 - 1
    assert card["receipts"] == len(turns) - 1 and card["seed"] == case["seed"]
    assert packets[0]["info"]["controls"] == case["controls"]
    frames = {}
    for packet, turn in zip(packets, turns, strict=True):
        frame = turn["frame"]
        assert frame == packet["frame"] == len(frames) + 4 and len(packet["recent"]) == 4
        assert turn["seconds"] == packet["seconds"] == frame / FPS
        for seconds, key in packet["recent"]:
            tick = len(frames) + 1
            assert seconds == tick / FPS and len(key) == 64 and key.isalnum()
            frames[tick] = key
        assert frames[frame] == turn["image_sha256"] == packet["image"]
    assert frames[1] == card["first"] and len(frames) == card["pictures"]
    assert len(set(frames.values())) == card["unique"]
    if role == "parent":
        assert card["unique"] == 1 and all(turn["tool"] == "skip" for turn in turns)
    else:
        start = card["start"]
        request = turns[start // 4 - 1]
        assert request["frame"] == start and request["tool"] == "click"
        point = card["point"]
        x, y = case["center"]
        assert request["params"] == point and x - 120 <= point["x"] < x + 120 and y - 40 <= point["y"] < y + 40
        ack = turns[start // 4]["previous"]
        assert ack["ok"] and ack["tool"] == "click" and ack["frame"] == start + 4
        assert packets[start // 4]["held"]["pointer"] == [point["x"], point["y"]]
        assert not any(ack.get(k) for k in ("notice", "dropped", "replaced", "error", "refused"))
        result = card["outcome"]
        assert start < ack["run_frame"] == card["applied"] < result["first_board"] <= card["first_move"]
        assert result["passed"] and result["verified"] > 0
        assert frames[result["first_board"]] == result["opening"]
        events = result.get("history", result.get("actions"))
        assert result["verified"] == sum("request" in event for event in events)
        for event in events + result.get("hints", []):
            assert event["seconds"] == event["frame"] / FPS
            assert frames[event["frame"]] == event.get("image", event.get("after"))
    photos = {key: checked(folder / "pictures" / (key + ".jpg"), key) for key in set(frames.values())}
    return {tick: photos[key] for tick, key in frames.items()}


@lru_cache(maxsize=8)
def picture(raw, viewport, box):
    with Image.open(BytesIO(raw)) as source:
        assert source.size == viewport and source.format == "JPEG"
        if box is None:
            x, y = (n // 2 for n in viewport)
            box = x - 350, y - 350, x + 350, y + 350
        image = source.crop(box).convert("RGB")
        return ImageOps.pad(image, (SIDE, SIDE), Image.Resampling.LANCZOS, color=image.getpixel((0, 0)))


def count(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def score(name, case, trial, tick):
    result = trial["outcome"]
    if tick < trial["start"]:
        return "Reading the controls", "Looking for " + case["label"], BLUE
    if tick < result["first_board"]:
        instruction = case["controls"].split(". ", 1)[0]
        return f'Clicks {case["label"]} once', f"“{instruction}.”", BLUE

    events = result.get("history", result.get("actions"))
    seen = [event for event in events if event["frame"] <= tick]
    if not seen:
        detail = "Start click confirmed" if tick >= trial["start"] + 4 else "Waiting for confirmation"
        return "Board visible", detail, BLUE

    last = seen[-1]
    if name == "walk":
        crates = f'{last["parked"]} of {result["crates"]} crates parked'
        moves = count(len(seen), "move")
        if last["kind"] == "final_push":
            return crates, f'{moves}   ·   Solved in {last["seconds"]:g} s', GREEN
        return crates, moves, BLUE
    if name == "field":
        safe = count(last["revealed"], "safe square")
        detail = count(len(seen), "safe click")
        hints = [hint for hint in result["hints"] if hint["frame"] <= tick]
        if hints:
            safe += "   ·   " + count(len({hint["flag"] for hint in hints}), "flag")
            detail += "   ·   " + count(len(hints), "hint")
        if result["terminal"] and tick >= result["terminal"]["frame"]:
            detail += "   ·   " + ("Cleared" if result["terminal"]["heading"] == "win" else "Hit a mine")
        elif tick == trial["pictures"]:
            detail += "   ·   Unfinished"
        return safe, detail, BLUE

    moves = sum("request" in event for event in seen)
    terminal = result["terminal"] and tick >= result["last"]["frame"]
    if name == "columns":
        drops = count(moves, "red drop")
        if terminal:
            outcome = {"player win": "Red wins", "computer win": "Yellow wins", "draw": "Draw"}
            return drops, f'{outcome[result["outcome"]]} at {last["seconds"]:g} s', GREEN if result["win"] else BLUE
        return drops, "The computer plays yellow", BLUE
    black, white = last["board"].count("B"), last["board"].count("W")
    if terminal:
        assert result["win"] and black > white
        return f"Black wins {black}–{white}", f'{moves} black moves   ·   {last["seconds"]:g} s', GREEN
    return f"Black {black}   ·   White {white}", count(moves, "black move"), BLUE


def timeline(trial, speed):
    result = trial["outcome"]
    finish = trial["pictures"]
    if result.get("terminal") and "last" in result:
        finish = result["last"]["frame"]
    elif result.get("win") and "actions" in result:
        finish = result["win"]["frame"]

    tick = 4
    while tick < trial["pictures"]:
        # Show the click and first move at normal speed. Fast-forward only the
        # idle time after the referee has confirmed the final board.
        pace = 1 if tick < trial["first_move"] else speed
        if tick >= finish:
            pace = 20
        if tick == trial["start"]:
            yield tick, "CLICK REQUEST", 28
        elif tick == max(trial["start"] + 4, result["first_board"]):
            yield tick, "OPENING POSITION", 12
        else:
            yield tick, f"{pace}× SPEED", 1
        tick = min(tick + pace, trial["pictures"])
    yield tick, "FINAL FRAME", 34


def clip(lab, fonts, plan, report, name):
    case = plan["cases"][name]
    pair = report["games"][name]
    trial = pair["trial"]
    title, author, box, speed, caption = GAMES[name]
    sides = {}
    for role in PANELS:
        assert pair[role]["notebook"] == plan["notebooks"][role]
        sides[role] = camera(lab / "pairs" / f"{name}-{role}", case, pair[role], role)
    assert all(sides["parent"][t] == sides["trial"][t] for t in range(1, trial["start"] + 1))
    assert len(sides["parent"]) == len(sides["trial"])

    base = Image.new("RGB", SIZE, "#f8fafc")
    draw = ImageDraw.Draw(base)
    draw.text((42, 48), "SDCP   /   KAGGLE PRACTICE", font=fonts["meta"], fill=BLUE, anchor="ls")
    draw.text((40, 113), title, font=fonts["title"], fill=INK, anchor="ls")
    byline = 64 + fonts["title"].getlength(title)
    draw.text((byline, 113), "Game by " + author, font=fonts["detail"], fill=MUTED, anchor="ls")
    assert fonts["caption"].getlength(caption) <= SIZE[0] - 84
    draw.text((42, 165), caption, font=fonts["caption"], fill=INK, anchor="ls")
    draw.rectangle((42, 191, 1238, 196), fill="#d2dee9")
    for x, label, color in PANELS.values():
        draw.text((x, 247), label, font=fonts["player"], fill=color, anchor="ls")

    for tick, label, repeats in timeline(trial, speed):
        page = base.copy()
        draw = ImageDraw.Draw(page)
        draw.text((1238, 48), "GAME TIME   /   " + label, font=fonts["meta"], fill=MUTED, anchor="rs")
        draw.text((1238, 113), f"{tick / FPS:.2f} s", font=fonts["clock"], fill=INK, anchor="rs")
        draw.rectangle((42, 191, 42 + round(1196 * tick / trial["pictures"]), 196), fill=BLUE)
        for role, (x, _, color) in PANELS.items():
            board = role == "trial" and tick >= trial["outcome"]["first_board"]
            page.paste(picture(sides[role][tick], tuple(case["viewport"]), box if board else None), (x, 270))
            if role == "parent":
                value, detail = "Waiting for the board", count(tick // 4, "decision") + "   ·   0 clicks"
            else:
                value, detail, color = score(name, case, trial, tick)
            assert fonts["score"].getlength(value) <= SIDE and fonts["detail"].getlength(detail) <= SIDE
            draw.text((x, 912), value, font=fonts["score"], fill=color, anchor="ls")
            draw.text((x, 955), detail, font=fonts["detail"], fill=MUTED, anchor="ls")
        yield page.tobytes(), repeats


def encode(clips, output):
    total = 0
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "buttons.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", "-metadata", "comment=" + LICENSE, str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for frames in clips:
                for pixels, repeat in frames:
                    for _ in range(repeat):
                        encoder.stdin.write(pixels)
                    total += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=total, seconds=total / FPS, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest())


def render(lab, font_dir, output):
    report = json.loads((lab / "comparison.json").read_bytes())
    plan = json.loads(checked(lab / "freeze.json", FREEZE))
    assert report["passed"] and report["freeze_sha256"] == FREEZE
    assert plan["cases"].keys() == GAMES.keys() == report["games"].keys()
    assert report["totals"] == dict(steps=992, pictures=3968, receipts=984, input_timeouts=0)
    faces = {"meta": ("barlow-semibold", 26), "clock": ("barlow-semibold", 58),
             "title": ("dm-sans-bold", 55), "caption": ("dm-sans", 32),
             "player": ("dm-sans-bold", 36), "score": ("dm-sans-bold", 43),
             "detail": ("dm-sans", 28)}
    fonts = {key: ImageFont.truetype(str(font_dir / (family + ".ttf")), size)
             for key, (family, size) in faces.items()}
    return encode((clip(lab, fonts, plan, report, name) for name in GAMES), output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for arg in ("lab", "fonts", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.fonts, args.output)))
