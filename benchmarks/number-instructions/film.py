"""Render synchronized board crops, verified transitions and exact practice instructions."""
from argparse import ArgumentParser
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


judge = run_path(str(Path(__file__).with_name("compare.py")))
digest = judge["digest"]
FPS, SIZE = 20, (1120, 978)
INK, MUTED, BLUE = "#142c46", "#405970", "#174dc9"
SIDES = {"parent": (36, "Previous player", INK), "trial": (580, "Revised player", BLUE)}
GAMES = {"slide": "Slide with arrow keys", "line": "Slide a line with one click", "numbers": "Merge equal numbers"}
CROPS = {"slide": (319, 192, 521, 394), "line": (319, 192, 521, 394), "numbers": (167, 271, 673, 777)}


@lru_cache(maxsize=12)
def board(path, name, viewport):
    data = path.read_bytes()
    assert judge["sha256"](data).hexdigest() == path.stem
    with Image.open(BytesIO(data)) as photo:
        assert photo.size == viewport
        return photo.convert("RGB").crop(CROPS[name]).resize((504, 504), Image.Resampling.LANCZOS)


def page(faces, title):
    image = Image.new("RGB", SIZE, "white")
    pen = ImageDraw.Draw(image)

    def text(x, y, value, style, color=INK, width=1048, anchor="ls"):
        face = faces[style]
        assert face.getlength(value) <= width, value
        pen.text((x, y), value, color, font=face, anchor=anchor)

    text(36, 43, "SDCP   /   KAGGLE PRACTICE", "meta", BLUE)
    text(34, 104, title, "title")
    return image, pen, text


def introduction(lab, plan, report, faces):
    image, pen, text = page(faces, "What does “slide” mean?")
    text(36, 189, "Three familiar boards, each with rewritten instructions.", "name", MUTED)
    labels = (("One swap", "Arrow keys"), ("A whole line", "Click a tile"), ("A merge", "H, J, K or L"))
    for i, (name, (label, move)) in enumerate(zip(GAMES, labels, strict=True)):
        pair = report["games"][name]
        assert pair["parent"]["first"] == pair["trial"]["first"]
        path = lab / "pairs" / (name + "-parent") / "pictures" / (pair["parent"]["first"] + ".jpg")
        photo = board(path, name, tuple(plan["cases"][name]["viewport"]))
        x = 36 + i * 360
        image.paste(photo.resize((328, 328), Image.Resampling.LANCZOS), (x, 254))
        text(x + 164, 657, label, "name", INK, 325, "ms")
        text(x + 164, 706, move, "body", BLUE, 325, "ms")
    pen.line((36, 786, 1084, 786), "#c6d3e1", 2)
    text(36, 888, "Both players got the same wording and 30 seconds per board.", "name")
    yield image.tobytes(), 74


def instruction(text, faces, y, field, value, color):
    text(36, y, field, "meta", MUTED, 150)
    lines = [""]
    for word in value.split():
        line = (lines[-1] + " " + word).strip()
        if faces["body"].getlength(line) > 875:
            lines.append(word)
        else:
            lines[-1] = line
    assert len(lines) <= 2 and " ".join(lines) == value
    for i, line in enumerate(lines):
        text(206, y + 32 * i, line, "body", color, 875)


def progress(name, outcome, tick):
    if name == "numbers":
        shifts = sum(e["frame"] <= tick for e in outcome["events"])
        scores = [e["score"] for e in outcome["score_readings"] if e["frame"] <= tick]
        return f"Confirmed shifts   {shifts}", f"Last score read   {scores[-1]}" if scores else "Reading the score"
    moves = [move for move in outcome["moves"] if move["frame"] <= tick]
    label = "Confirmed swaps" if name == "slide" else "Confirmed clicks"
    detail = f"Tiles shifted   {sum(move['tiles'] for move in moves)}"
    if outcome["won_s"] is not None and tick / FPS >= outcome["won_s"]:
        detail = f"Solved in {outcome['won_s']:.1f} seconds"
    elif tick == 596:
        detail = "Unfinished at the time limit"
    return f"{label}   {len(moves)}", detail


def highlight(pen, x, example, tick):
    # The empty square in the resulting board is the tile the player clicked.
    cell = example["after"].index(0)
    row, col = divmod(cell, 4)
    scale = 504 / 202
    left = x + round((5 + col * 48) * scale)
    top = 325 + round((5 + row * 48) * scale)
    pen.rectangle((left + 3, top + 3, left + 116, top + 116), outline=BLUE, width=6)
    if tick == example["input_frame"]:
        return f"Click on tile {example['before'][cell]}"
    return f"One click moved {example['tiles']} tiles"


def clip(lab, name, case, pair, faces, camera):
    base, draw, text = page(faces, GAMES[name])
    instruction(text, faces, 149, "DESCRIPTION", case["description"], INK)
    instruction(text, faces, 223, "CONTROLS", case["controls"], BLUE)
    draw.rectangle((36, 950, 1084, 956), "#dce5ee")
    pictures = {}
    for role, (x, label, color) in SIDES.items():
        text(x, 304, label, "name", color)
        folder = lab / "pairs" / f"{name}-{role}"
        _, images, _ = camera(folder, case, dict(pair[role], outcome=None))
        pictures[role] = {tick: folder / "pictures" / (key + ".jpg") for tick, key in images.items()}
    stops = {}
    if name == "line":
        moves = pair["trial"]["outcome"]["moves"]
        example = max(moves, key=lambda m: m["tiles"], default=None)
        if example and example["tiles"] >= 2:
            stops = {example["input_frame"]: example, example["frame"]: example}
    for tick in range(4, 600, 4):
        frame = base.copy()
        pen = ImageDraw.Draw(frame)
        repeat = 40 if tick in stops else 22 if tick in (4, 596) else 1
        label = "PAUSED" if repeat > 1 else "4× SPEED"
        stamp = f"{label}   /   {tick / FPS:.1f} of 30 s"
        pen.text((1084, 43), stamp, font=faces["meta"], fill=MUTED, anchor="rs")
        pen.rectangle((36, 950, 36 + round(1048 * tick / 596), 956), BLUE)
        for role, (x, _, color) in SIDES.items():
            field = board(pictures[role][tick], name, tuple(case["viewport"]))
            frame.paste(field, (x, 325))
            value, detail = progress(name, pair[role]["outcome"], tick)
            if role == "trial" and tick in stops:
                detail = highlight(pen, x, stops[tick], tick)
            pen.text((x, 882), value, font=faces["value"], fill=color, anchor="ls")
            pen.text((x, 924), detail, font=faces["body"], fill=MUTED, anchor="ls")
        yield frame.tobytes(), repeat


def summary(faces, report):
    image, pen, text = page(faces, "Three paired puzzles")
    for x, label, color in ((36, "Outcome", INK), (518, "Previous", INK), (829, "Revised", BLUE)):
        text(x, 216, label, "name", color)
    rows = (("Arrow puzzle", "slide", "won_s"), ("Click puzzle", "line", "won_s"),
            ("Verified shifts", "numbers", "count"), ("Verified merge points", "numbers", "verified_merge_points"),
            ("Last score read", "numbers", "last_agreeing_score"))
    for i, (label, name, key) in enumerate(rows):
        y = 315 + i * 105
        pen.line((36, y - 65, 1084, y - 65), "#c6d3e1", 2)
        text(36, y, label, "name")
        for x, role, color in ((518, "parent", INK), (829, "trial", BLUE)):
            value = report["games"][name][role]["outcome"][key]
            if key == "won_s":
                value = "Unfinished" if value is None else f"{value:.1f} s"
            text(x, y, "—" if value is None else str(value), "value", color, 255)
    text(36, 855, "Verified points count merges with a confirmed move and two clear boards.", "body")
    text(36, 899, "The last score comes from matching numbers on the game’s two counters.", "body", MUTED)
    yield image.tobytes(), 112


def render(lab, benchmarks, fonts, output):
    plan, report = judge["checked"](lab, benchmarks)
    style = benchmarks / "combined-briefs/film.py"
    source = benchmarks / "rewritten-objectives/film.py"
    assert digest(style) == "5fffe4ac4e1850591414df2b0f2f562e83a1eec2411619607411fdbeb0f5c248"
    assert digest(source) == "be181ba18039ffa22c40105b3eac0e74d37b5eb7500b93d673e4fc96eada2fd4"
    faces = run_path(str(style))["fonts"](fonts)
    camera = run_path(str(source))["camera"]
    clips = [introduction(lab, plan, report, faces)]
    for name, case in plan["cases"].items():
        clips.append(clip(lab, name, case, report["games"][name], faces, camera))
    clips.append(summary(faces, report))
    frames = 0
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "puzzles.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", "-metadata", "comment=Fifteen by Simon Tatham. 2048 by Gabriele Cirulli.",
                   str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for shots in clips:
                for pixels, repeat in shots:
                    for _ in range(repeat):
                        encoder.stdin.write(pixels)
                    frames += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=frames, seconds=frames / FPS, fps=FPS, size=SIZE, bytes=output.stat().st_size,
                sha256=digest(output), comparison_sha256=digest(lab / "comparison.json"),
                freeze_sha256=report["freeze_sha256"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "fonts", "output"):
        cli.add_argument(arg, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.benchmarks, args.fonts, args.output), indent=2))
