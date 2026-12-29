"""Play both organizer cameras on the same clock and count only verified drops.

python -I -B film.py LAB SITE_FONTS rings.mp4

Use the scored pairs, browser.json and comparison.json from the matched games.
Requires Pillow, the public site's TTF files and FFmpeg with libx264.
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


FPS = 20
PAGE = (1280, 1000)
SCREEN = (580, 504)
INK, MUTED, BLUE, GREEN = "#11263f", "#445b72", "#1e50be", "#067058"
PANELS = {"parent": (42, "Previous player", INK), "trial": (658, "Updated rule reader", BLUE)}


@lru_cache(maxsize=8)
def picture(path, size):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == path.stem
    with Image.open(BytesIO(data)) as original:
        assert original.size == size
        return ImageOps.pad(original.convert("RGB"), SCREEN, Image.Resampling.LANCZOS, color="black")


def recording(folder, case, card, notebook):
    assert card["notebook"] == notebook and card["requested_count"] == case["count"]
    assert card["complete_schedule"] and card["moves_verified"] and not card["unverified"]
    raw = (folder / "pictures.json").read_bytes()
    assert sha256(raw).hexdigest() == card["evidence"]["pictures.json"]
    packets = json.loads(raw)
    assert packets[0]["info"]["description"] == case["description"]
    frames = {}
    for tick, packet in zip(range(4, case["seconds"] * FPS, 4), packets, strict=True):
        assert packet["frame"] == tick
        for frame, (time, key) in zip(range(tick - 3, tick + 1), packet["recent"], strict=True):
            assert time == frame / FPS and len(key) == 64 and key.isalnum()
            frames[frame] = key
        assert packet["image"] == frames[tick]
    assert frames[1] == card["first_photo"] and frames[len(frames)] == card["last_photo"]
    for event in card["setup"] + card["transfers"]:
        assert frames[event["frame"]] == event["photo"]
    assert all(drop["legal_and_delivered"] for drop in card["transfers"])
    if card["minimum_met"]:
        finish = card["finished_stack"]
        assert frames[finish["frame"]] == finish["photo"]
        assert finish["seconds"] == finish["frame"] / FPS
        assert card["setup_verified"] and len(card["transfers"]) == 2 ** case["count"] - 1
    return [folder / "pictures" / (key + ".jpg") for key in frames.values()]


def scoreboard(draw, x, color, card, frame, fonts):
    total = card["minimum_drops"]
    drops = [event for event in card["transfers"] if event["frame"] <= frame]
    finish = card["finished_stack"]
    solved = card["minimum_met"] and frame >= finish["frame"]
    if solved:
        color = GREEN
        detail = f'Solved in {finish["seconds"]:g} s with the fewest moves'
    elif not card["orders"]:
        detail = f'No moves made   ·   {card["setup"][0]["count"]} rings on the board'
    elif drops:
        move = drops[-1]
        pegs = ("left", "middle", "right")
        origin, target = pegs[move["from"] - 1], pegs[move["to"] - 1]
        detail = f'Last drop   ·   Ring {move["ring"]} from {origin} to {target}'
    else:
        count = max(step["count"] for step in card["setup"] if step["frame"] <= frame)
        detail = f"{count} rings on the board"

    draw.text((x, 861), f"{len(drops)} / {total} legal drops", font=fonts["score"], fill=color, anchor="ls")
    for index in range(total):
        start = round(index * SCREEN[0] / total)
        end = round((index + 1) * SCREEN[0] / total)
        fill = color if index < len(drops) else "#d2dee9"
        draw.rectangle((x + start, 884, x + end - 4, 898), fill=fill)
    assert fonts["detail"].getlength(detail) <= SCREEN[0]
    draw.text((x, 950), detail, font=fonts["detail"], fill=color if solved else MUTED, anchor="ls")


def clip(lab, fonts, plan, report, name):
    case = plan["cases"][name]
    cards = report["games"][name]
    assert cards["parent"]["first_photo"] == cards["trial"]["first_photo"]
    sides = {}
    for role in PANELS:
        folder = lab / "pairs" / f"{name}-{role}"
        sides[role] = recording(folder, case, cards[role], plan["notebooks"][role])

    base = Image.new("RGB", PAGE, "#f8fafc")
    draw = ImageDraw.Draw(base)
    draw.text((42, 47), "SDCP   /   KAGGLE PRACTICE", font=fonts["meta"], fill=BLUE, anchor="ls")
    title = f'Can it move all {case["count"]} rings to the right?'
    draw.text((40, 118), title, font=fonts["title"], fill=INK, anchor="ls")
    # Quote the actual destination clause in the first game, then the size restriction.
    rules = case["description"].removeprefix(case["setup"]).strip().split(". ")
    excerpt = rules[0] + "." if name == "default" else rules[-1]
    quote = f"Reworded rule   “{excerpt}”"
    assert fonts["quote"].getlength(quote) <= PAGE[0] - 84
    draw.text((42, 178), quote, font=fonts["quote"], fill=MUTED, anchor="ls")
    draw.line((42, 209, 1238, 209), fill="#c9d6e2", width=2)
    for x, label, color in PANELS.values():
        draw.text((x, 259), label, font=fonts["player"], fill=color, anchor="ls")

    end = len(sides["trial"])
    tick = 1
    while True:
        # Leave the setup in real time so both plus clicks are visible.
        speed = 1 if tick < 2 * FPS else (2 if name == "default" else 5)
        page = base.copy()
        draw = ImageDraw.Draw(page)
        label = "FINAL FRAME" if tick == end else f"GAME CLOCK   /   {speed}× SPEED"
        draw.text((1238, 47), label, font=fonts["meta"], fill=MUTED, anchor="rs")
        draw.text((1238, 118), f"{tick / FPS:.2f} s", font=fonts["clock"], fill=INK, anchor="rs")
        for role, (x, _, color) in PANELS.items():
            page.paste(picture(sides[role][tick - 1], tuple(case["viewport"])), (x, 280))
            scoreboard(draw, x, color, cards[role], tick, fonts)
        yield page.tobytes(), FPS if tick == end else 1
        if tick == end:
            break
        tick = min(tick + speed, end)


def render(lab, font_dir, output):
    report = json.loads((lab / "comparison.json").read_bytes())
    raw = (lab / "browser.json").read_bytes()
    assert sha256(raw).hexdigest() == report["browser_sha256"]
    plan = json.loads(raw)
    faces = {"meta": ("barlow-semibold", 26), "clock": ("barlow-semibold", 58),
             "title": ("dm-sans-bold", 55), "quote": ("dm-sans", 31),
             "player": ("dm-sans-bold", 36), "score": ("dm-sans-bold", 46),
             "detail": ("dm-sans", 28)}
    fonts = {key: ImageFont.truetype(str(font_dir / (family + ".ttf")), size)
             for key, (family, size) in faces.items()}
    frames = 0
    with TemporaryDirectory(dir=output.parent) as scratch:
        movie = Path(scratch) / "rings.mp4"
        command = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{PAGE[0]}x{PAGE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an",
                   "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "15",
                   "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                   "-metadata", "comment=Game footage from Tower of Hanoi by Douile", str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for name in ("default", "five"):
                for pixels, repeat in clip(lab, fonts, plan, report, name):
                    for _ in range(repeat):
                        encoder.stdin.write(pixels)
                    frames += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=frames, seconds=frames / FPS, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for arg in ("lab", "fonts", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a fresh output filename")
    print(json.dumps(render(args.lab, args.fonts, args.output)))
