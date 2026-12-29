"""Compare the previous and revised players on five rewritten instructions.

python3 -I -B film.py LAB SITE_FONTS OUTPUT/starts.mp4

LAB contains the extracted pairs, freeze.json and comparison.json. SITE_FONTS
is the public checkout's site/fonts directory. Reuse the published camera
readers and MIT notice. Only the labels, clock and click markers are overlays.
"""

from argparse import ArgumentParser, RawDescriptionHelpFormatter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps


FREEZE = "862f126797797df910162a9b30691e4d62b3c08d5535ed021cf4070c2158d997"
FPS = 20
SIZE = (1264, 1080)
PANEL = 580
INK, MUTED, BLUE, GREEN = "#172e47", "#425b72", "#174dc9", "#077054"
READERS = {
    "board-buttons": "b105f00551dfcd8775f2d3ce8f26bc9495f5c1a54792b63581b5452b3666957f",
    "clear-shots": "207e51da5b47c6709f9973da1857469e19192a0cd332e83958942d4405b1c04c",
}
SPEED = {"walk": 2, "columns": 1, "field": 4, "discs": 5, "word": 4}
CAPTION = {
    "walk": "I gave both players the new wording.",
    "columns": "The revised player reads either word order.",
    "field": "The player finds Start in the lower left.",
    "discs": "Black needs more discs than white to win.",
    "word": "Each white light confirms a hit on red.",
}


def reader(benchmarks, name):
    path = benchmarks / name / "film.py"
    if sha256(path.read_bytes()).hexdigest() != READERS[name]:
        raise ValueError(f"Changed camera reader at {path}")
    return run_path(str(path))


def typefaces(folder):
    faces = {"meta": ("barlow-semibold", 36), "headline": ("dm-sans-bold", 65),
             "copy": ("dm-sans", 41), "player": ("dm-sans-bold", 43),
             "result": ("dm-sans-bold", 48), "detail": ("dm-sans", 36)}
    return {key: ImageFont.truetype(str(folder / (name + ".ttf")), size)
            for key, (name, size) in faces.items()}


def timeline(name, trial, request, first):
    # Hold only recorded camera frames. Jump to the last supplied picture
    # after a completed board, retaining its actual time on both clocks.
    if name == "walk":
        yield 1, "OPENING", 52
    yield request, "CLICK REQUEST", 42 if name == "walk" else 33
    outcome = trial.get("outcome", {})
    finish = trial["pictures"]
    if name == "walk":
        finish = outcome["win"]["frame"]
    elif outcome.get("terminal") and "last" in outcome:
        finish = outcome["last"]["frame"]
    if name == "word":
        shot = trial["shots"][0]
        for tick in range(first, shot["first_lit"]):
            if tick == shot["request"]:
                yield tick, "FIRST SHOT", 17
            else:
                yield tick, "1× SPEED", 1
        first = shot["first_lit"]
    speed = SPEED[name]
    for tick in range(first, min(finish, trial["pictures"]), speed):
        yield tick, f"{speed}× SPEED", 1
    if finish < trial["pictures"]:
        yield finish, "RESULT", 12
    yield trial["pictures"], "FINAL FRAME", 62 if name == "word" else 32


def menu(raw, case, point=None):
    # Use the same crop on both sides and preserve the relative button position.
    with Image.open(BytesIO(raw)) as source:
        assert source.size == tuple(case["viewport"]) and source.format == "JPEG"
        cx, cy = case.get("center", (source.width / 2, source.height / 2))
        side = min(source.height, 464)
        left = round(cx * (1 - side / source.width))
        top = round(cy * (1 - side / source.height))
        image = source.crop((left, top, left + side, top + side)).convert("RGB")
    if point:
        x, y = point[0] - left, point[1] - top
        ImageDraw.Draw(image).ellipse((x - 67, y - 67, x + 67, y + 67),
                                      outline="#71ebff", width=4)
    return image.resize((PANEL, PANEL), Image.Resampling.LANCZOS)


def target_view(shots, frames, lights, trial, tick):
    image = shots["decode"](frames[tick])
    for shot in trial["shots"]:
        if shot["request"] <= tick < shot["first_lit"]:
            shots["cursor"](image, shot)
    view = ImageOps.pad(image, (PANEL, PANEL), Image.Resampling.LANCZOS, color=image.getpixel((0, 0)))
    hits = lights[tick].count("H")
    label = f'{hits} of {len(trial["timeline"])} hits'
    detail = f'{lights[tick].count("F")} green hits'
    return view, (label, detail, GREEN if hits >= 12 else BLUE)


def board_view(boards, name, frames, case, trial, tick):
    box = boards["GAMES"][name][2]
    view = boards["picture"](frames[tick], tuple(case["viewport"]), box)
    label, detail, color = boards["score"](name, case, trial, tick)
    if name == "field":
        label = label.split("   ·   ")[0]
        hints = sum(hint["frame"] <= tick for hint in trial["outcome"]["hints"])
        if hints:
            detail = boards["count"](hints, "hint") + " used"
        if tick == trial["pictures"] and not trial["outcome"]["terminal"]:
            detail += "   ·   Unfinished"
    return view, (label, detail, color)


def page(fonts, title, instruction, name, tick, pace, end, panels):
    page = Image.new("RGB", SIZE, "#f8fafc")
    draw = ImageDraw.Draw(page)

    def text(x, y, message, style, color, width, anchor="ls"):
        font = fonts[style]
        assert font.getlength(message) <= width, f"Text overflow: {message}"
        draw.text((x, y), message, font=font, fill=color, anchor=anchor)

    text(36, 50, f"SDCP   /   KAGGLE PRACTICE   /   {title.upper()}", "meta", BLUE, 775)
    text(1228, 50, f"{tick / FPS:.2f} s    /    {pace}", "meta", MUTED, 410, "rs")
    headline, caption = f"“{instruction}”", CAPTION[name]
    if tick == 1:
        headline = "I changed one sentence per game"
        caption = "The previous player missed all five starts."
    if name == "word" and tick == end:
        headline = "The revised player started all five"
        caption = "The previous player skipped all 645 decisions."
    text(34, 137, headline, "headline", INK, 1194)
    text(36, 198, caption, "copy", MUTED, 1192)
    draw.rectangle((36, 227, 1228, 232), fill="#ced8e2")
    draw.rectangle((36, 227, 36 + round(1192 * tick / end), 232), fill=BLUE)
    for x, player, color, panel in zip((36, 648), ("Previous player", "Revised player"),
                                      (INK, BLUE), panels, strict=True):
        picture, (result, detail, result_color) = panel
        assert picture.size == (PANEL, PANEL)
        text(x, 298, player, "player", color, PANEL)
        page.paste(picture, (x, 324))
        if tick != 1:
            text(x, 978, result, "result", result_color, PANEL)
            text(x, 1036, detail, "detail", MUTED, PANEL)
    if tick == 1:
        text(36, 976, "The original instruction", "detail", MUTED, 1192)
        text(36, 1042, "“Click Play to start.”", "result", INK, 1192)
    return page


def chapter(lab, plan, report, name, fonts, boards, shots):
    case, pair = plan["cases"][name], report["games"][name]
    trial = pair["trial"]
    pictures = {}
    for role, notebook in plan["notebooks"].items():
        folder = lab / "pairs" / f"{name}-{role}"
        card = pair[role]
        assert notebook == card["notebook"] and not card["input_timeouts"]
        if name == "word":
            pictures[role], lights, _ = shots["camera"](folder, card, case, notebook)
            if role == "trial":
                lamps = lights
        else:
            pictures[role] = boards["camera"](folder, case, card, role)

    if name == "word":
        opening = trial["opening"]
        request, first = opening["request"], opening["first_play_frame"]
        point, title = opening["point"], "Target practice"
    else:
        request, first = trial["start"], trial["outcome"]["first_board"]
        point = trial["point"]["x"], trial["point"]["y"]
        title = boards["GAMES"][name][0]
    left, right = pictures["parent"], pictures["trial"]
    assert len(left) == len(right) == trial["pictures"]
    assert pair["parent"]["calls"] == {"skip": pair["parent"]["steps"]}
    assert all(frame == left[1] for frame in left.values())
    assert all(left[t] == right[t] for t in range(1, request + 1))
    instruction = case["controls"].split(". ", 1)[0] + "."
    previous = menu(left[1], case)
    for tick, pace, repeats in timeline(name, trial, request, first):
        summary = ("Still on the menu", boards["count"](tick // 4, "decision") + "   ·   0 clicks", INK)
        if tick < request:
            revised = previous, summary
        elif tick == request:
            click = menu(right[tick], case, point)
            revised = click, (f'Clicks {case["label"]}', "Circle marks the click", BLUE)
        elif name == "word":
            revised = target_view(shots, right, lamps, trial, tick)
        else:
            revised = board_view(boards, name, right, case, trial, tick)
        panels = (previous, summary), revised
        yield page(fonts, title, instruction, name, tick, pace, trial["pictures"], panels), repeats


def render(lab, fonts, output):
    benchmarks = fonts.resolve().parents[1] / "benchmarks"
    boards, shots = (reader(benchmarks, name) for name in READERS)
    raw = (lab / "freeze.json").read_bytes()
    plan = json.loads(raw)
    report = json.loads((lab / "comparison.json").read_bytes())
    assert report["passed"] and report["freeze_sha256"] == sha256(raw).hexdigest() == FREEZE
    assert report["totals"] == dict(steps=1290, pictures=5160, receipts=1280, input_timeouts=0)
    assert list(plan["cases"]) == list(SPEED) and report["games"].keys() == SPEED.keys()
    assert sum(pair["parent"]["calls"].get("skip", 0) for pair in report["games"].values()) == 645
    assert boards["SIDE"] == PANEL and boards["FPS"] == shots["FPS"] == FPS
    styles = typefaces(fonts)
    frames, starts = 0, {}
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "starts.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", "-metadata", "comment=" + boards["LICENSE"], str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for name in SPEED:
                starts[name] = frames / FPS
                for frame, repeats in chapter(lab, plan, report, name, styles, boards, shots):
                    pixels = frame.tobytes()
                    for _ in range(repeats):
                        encoder.stdin.write(pixels)
                    frames += repeats
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=frames, seconds=frames / FPS, starts=starts, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest(), freeze_sha256=report["freeze_sha256"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for arg in ("lab", "fonts", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.fonts, args.output), indent=2))
