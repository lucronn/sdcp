"""Render the matched browser cameras, sampling every 200 ms on both sides.

python3 -I -B film.py LAB SITE_FONTS controls.mp4

LAB contains freeze.json, comparison.json and pairs/{memory,flight,drag,aim}-{parent,trial}.
Use the public checkout's site/fonts and benchmarks/rewritten-objectives/film.py.
Requires Pillow and FFmpeg with libx264. The input line counts commands requested
by the player, including menu actions. Only the picture referee awards points.
The white ring marks the first shot request at its original viewport coordinates.
"""

from argparse import ArgumentParser, RawDescriptionHelpFormatter
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps


PREVIOUS_FILM = "be181ba18039ffa22c40105b3eac0e74d37b5eb7500b93d673e4fc96eada2fd4"
GAMES = {
    "memory": ("Repeat the flashes", "round", 30),
    "flight": ("Fly through the gaps", "gate", 45),
    "drag": ("Drag the red ball onto blue", "verified drop", 30),
    "aim": ("Hit red and avoid green", "target hit", 30),
}
INK, MUTED, BLUE = "#172e47", "#425b72", "#174dc9"
PANELS = {"parent": (36, "Previous player", INK), "trial": (580, "Revised player", BLUE)}
SIZE, SCREEN = (1120, 854), (504, 378)
FPS = 20
LICENSE = """MIT License

Memory game — Copyright (c) 2024 Ariel Ben Zikri
Flight game — Copyright (c) 2026 Priyanshu Sharma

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


def previous_film(fonts):
    path = fonts.resolve().parents[1] / "benchmarks/rewritten-objectives/film.py"
    assert sha256(path.read_bytes()).hexdigest() == PREVIOUS_FILM
    return run_path(str(path))


@lru_cache(maxsize=8)
def picture(path, viewport):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == path.stem
    with Image.open(BytesIO(data)) as image:
        assert image.size == viewport
        rgb = image.convert("RGB")
        return ImageOps.pad(rgb, SCREEN, Image.Resampling.LANCZOS, color=rgb.getpixel((0, 0)))


def inputs(turns):
    """Count requested button presses, including key-down edges in timed sequences."""
    counts = Counter()
    labels = {}
    for row in turns:
        tool, params = row["tool"], row["params"]
        if tool == "press_key":
            counts[params["key"]] += 1
        elif tool == "sequence":
            held = set()
            for step in params["steps"]:
                keys = set(step.get("keys", ()))
                counts.update(sorted(keys - held))
                held = keys
        elif tool in ("click", "drag"):
            counts[tool.title()] += 1
        else:
            assert tool == "skip"
        labels[row["frame"]] = "   ·   ".join(f"{button} × {n}" for button, n in counts.items())
    return labels


def recording(folder, case, card, prior):
    # Reuse the checked camera clock and brief. This referee supplies event
    # counts instead of the earlier film's board transitions.
    _, frames, _ = prior["camera"](folder, case, dict(card, outcome=None))
    result = card["outcome"]
    raw = prior["checked"](folder / "turns.jsonl", card["evidence"]["turns.jsonl"])
    turns = list(map(json.loads, raw.splitlines()))
    commands = inputs(turns)
    score, previous = {}, 0
    for event in result["events"]:
        tick = event["frame"]
        assert tick in frames and tick >= previous
        assert event["count"] >= score.get(previous, 0)
        previous = tick
        score[tick] = event["count"]
    assert score.get(previous, 0) == result["count"]

    points = 0
    by_turn = {}
    for tick, key in frames.items():
        points = score.get(tick, points)
        if tick % 4 == 0:
            by_turn[tick] = folder / "pictures" / (key + ".jpg"), commands[tick], points
    return by_turn, turns


def first_shot(turns, card):
    """Distinguish a requested shot from a click on the menu."""
    for row in turns:
        if row["tool"] == "click" and card["start"] and row["frame"] > card["start"]:
            return row["frame"], row["params"]
    return None, None


def mark_click(draw, x, point, viewport):
    width, height = viewport
    assert 0 <= point["x"] < width and 0 <= point["y"] < height
    scaled = round(SCREEN[0] * height / width)
    assert scaled <= SCREEN[1]
    cx = x + round(SCREEN[0] * point["x"] / width)
    cy = 325 + round((SCREEN[1] - scaled) / 2) + round(scaled * point["y"] / height)
    draw.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), outline="white", width=3)


def clip(lab, fonts, prior, plan, report, name):
    case = plan["cases"][name]
    title, unit, seconds = GAMES[name]
    assert case["seconds"] == seconds
    sides, shots = {}, {}
    pair = report["games"][name]
    assert pair["parent"]["first"] == pair["trial"]["first"]
    for role in PANELS:
        card = pair[role]
        assert card["notebook"] == plan["notebooks"][role]
        sides[role], turns = recording(lab / "pairs" / (name + "-" + role), case, card, prior)
        if name == "aim":
            at, point = first_shot(turns, card)
            if at:
                shots.setdefault(at, {})[role] = point

    def font(family, size):
        return ImageFont.truetype(str(fonts / (family + ".ttf")), size)

    heading, player = font("dm-sans-bold", 49), font("dm-sans-bold", 32)
    meta, body = font("barlow-semibold", 24), font("dm-sans", 26)
    clock, value = font("barlow-semibold", 48), font("barlow-semibold", 39)
    base = Image.new("RGB", SIZE, "white")
    draw = ImageDraw.Draw(base)
    draw.text((36, 43), "SDCP   /   KAGGLE PRACTICE", font=meta, fill=BLUE, anchor="ls")
    draw.text((34, 101), title, font=heading, fill=INK, anchor="ls")
    draw.text((36, 146), "Same game, same goal. Both players got these reworded controls.",
              font=body, fill=MUTED, anchor="ls")
    lines, face = prior["quote"](case["controls"], fonts)
    draw.line((38, 167, 38, 259), width=5, fill=BLUE)
    for i, line in enumerate(lines):
        y = 213 + (i - (len(lines) - 1) / 2) * 35
        draw.text((58, y), line, font=face, fill=INK, anchor="lm")
    for x, label, color in PANELS.values():
        draw.text((x, 307), label, font=player, fill=color, anchor="ls")
    draw.rectangle((36, 813, 1084, 819), fill="#dce5ee")

    end = seconds * FPS - 4
    for tick in range(4, end + 1, 4):
        page = base.copy()
        draw = ImageDraw.Draw(page)
        held = tick in (4, end) or tick in shots
        speed = "GAME CLOCK" if held else "GAME CLOCK   /   4× SPEED"
        if tick in shots:
            speed = "WHITE RING   /   REQUESTED CLICK"
        draw.text((1084, 43), speed, font=meta, fill=MUTED, anchor="rs")
        draw.text((1084, 101), f"{tick / FPS:.1f} s", font=clock, fill=INK, anchor="rs")
        draw.rectangle((36, 813, 36 + round(1048 * tick / end), 819), fill=BLUE)
        for role, (x, _, color) in PANELS.items():
            image, buttons, points = sides[role][tick]
            page.paste(picture(image, tuple(case["viewport"])), (x, 325))
            if role in shots.get(tick, {}):
                mark_click(draw, x, shots[tick][role], case["viewport"])
            score = f"{points} {unit}" + ("" if points == 1 else "s")
            if name == "flight":
                score = "Best flight   ·   " + score
            if name == "memory":
                score += " completed"
            draw.text((x, 751), score, font=value, fill=color, anchor="ls")
            actions = "Requested    " + buttons if buttons else "No input requested"
            assert body.getlength(actions) <= SCREEN[0]
            draw.text((x, 790), actions, font=body, fill=MUTED, anchor="ls")
        yield page.tobytes(), 15 if held else 1


def encode(clips, output):
    total = 0
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "controls.mp4"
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


def render(lab, fonts, output):
    prior = previous_film(fonts)
    report = json.loads((lab / "comparison.json").read_bytes())
    plan = json.loads(prior["checked"](lab / "freeze.json", report["freeze_sha256"]))
    assert plan["cases"].keys() == GAMES.keys() == report["games"].keys()
    return encode((clip(lab, fonts, prior, plan, report, name) for name in GAMES), output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for arg in ("lab", "fonts", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.fonts, args.output)))
