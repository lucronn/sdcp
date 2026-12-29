"""Render a paired film from the two verified game cameras and the 12 live results."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps


judge = run_path(str(Path(__file__).with_name("familiar_score.py")))
read, digest = judge["read"], judge["digest"]
SIZE = 1280, 720
FPS, SPEED, LAST = 20, 4, 596
WIDTH, HEIGHT = 592, 396
INK, MATTE, LINE = "#0c1727", "#1b2f45", "#33465c"
WHITE, MUTED, LIME, SKY = "#f4f8ff", "#b4c4d9", "#c1f780", "#91c9fc"
PLAYERS = {"reference": (36, "SDCP  #397", SKY), "trial": (652, "Revised SDCP", LIME)}
# One clip per game. Both instruction sets appear in the closing table.
CLIPS = {
    "drag": (2, "Drag the red ball onto the blue square", "drop", "Completed drops"),
    "aim": (2, "Hit the red targets and avoid the green ones", "hit", "Red targets hit"),
    "columns": (1, "Drop a disc into a column to line up four", "disc", "Discs placed"),
    "runner": (2, "Jump over the obstacles", "clearance", "Obstacles cleared"),
    "discs": (1, "Trap white discs between two black ones", "capture move", "Capture moves"),
    "field": (2, "Uncover safe squares without hitting a mine", "safe square", "Safe squares"),
}


def fonts(benchmarks):
    folder = benchmarks.parent / "site/fonts"
    files = {
        "dm-sans": "b0ae3e89a7d3ef2b1838bb4b1ceb0b17cc3435af061eee809d76aa623ff116e9",
        "dm-sans-bold": "2a8e7f713ee79fbccdef3cef5c787aff47580299f7da60144961e7db2ec08211",
        "barlow-semibold": "cb75439ae401f77624d5b268ea25fd7556e34803fccbd2f92e937a4f3856a1da",
    }
    for name, pin in files.items():
        assert digest(folder / f"{name}.ttf") == pin

    def face(size, name="dm-sans-bold"):
        return ImageFont.truetype(str(folder / f"{name}.ttf"), size)

    return dict(title=face(47), body=face(27, "dm-sans"), number=face(35), name=face(29),
                time=face(25, "dm-sans"), label=face(23, "barlow-semibold"))


def text(draw, faces, xy, content, style, color=WHITE, *, right=False, width=1208):
    font = faces[style]
    if font.getlength(content) > width:
        raise ValueError(f"Caption too long for {width} pixels: {content}")
    draw.text(xy, content, fill=color, font=font, anchor="rs" if right else "ls")


def timeline(family, card):
    """Translate verified gameplay events into time-stamped units, never keyboard counts."""
    progress = card["progress"]
    outcome = card["outcome"]
    if not progress["count"]:
        return []
    if family == "field":
        events = [(e["frame"], e["revealed"]) for e in outcome["actions"] if e["kind"] == "reveal"]
    else:
        if family == "runner":
            ticks = [e["behind"] for e in outcome["clearances"]]
        elif family in ("columns", "discs"):
            ticks = [e["frame"] for e in outcome["history"] if "request" in e]
        else:
            ticks = [e["frame"] for e in outcome["events"]]
        events = [(tick, i) for i, tick in enumerate(ticks, 1)]
    assert events[0][0] == progress["first_point_frame"]
    assert events[-1][1] == progress["count"]
    assert all(0 < t <= LAST for t, _ in events)
    assert all(t < u and a < b for (t, a), (u, b) in zip(events, events[1:]))
    return events


@lru_cache(maxsize=12)
def picture(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != path.stem:
        raise ValueError(f"Changed camera image {path.name}")
    with Image.open(BytesIO(data)) as image:
        return ImageOps.contain(image.convert("RGB"), (WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def page(faces, title, detail, category):
    image = Image.new("RGB", SIZE, INK)
    draw = ImageDraw.Draw(image)
    text(draw, faces, (36, 38), "SDCP    /    LOCAL PRACTICE", "label", LIME)
    text(draw, faces, (1244, 38), category, "label", MUTED, right=True)
    text(draw, faces, (34, 96), title, "title")
    text(draw, faces, (36, 138), detail, "body", MUTED)
    return image


def panels(frame, faces, cameras, tick):
    draw = ImageDraw.Draw(frame)
    for side, (x, title, color) in PLAYERS.items():
        text(draw, faces, (x, 191), title, "name", color)
        photo = picture(cameras[side][tick - 1])
        pad = (WIDTH - photo.width) // 2, (HEIGHT - photo.height) // 2
        draw.rectangle((x, 210, x + WIDTH - 1, 210 + HEIGHT - 1), fill=MATTE)
        frame.paste(photo, (x + pad[0], 210 + pad[1]))


def status(draw, faces, x, tick, unit, events, progress, color):
    index = bisect_right(events, (tick, float("inf")))
    score = events[index - 1][1] if index else 0
    suffix = unit if score == 1 else unit + "s"
    text(draw, faces, (x + WIDTH, 192), f"{score} {suffix}", "number", WHITE, width=336, right=True)
    entry = progress["entry_frame"]
    if entry is None or tick < entry:
        text(draw, faces, (x, 654), "Waiting to start", "time", MUTED)
        return
    text(draw, faces, (x, 654), f"Started at {entry / FPS:g} s", "time", WHITE, width=230)
    if score:
        label = f"First {unit} at {events[0][0] / FPS:g} s"
        text(draw, faces, (x + WIDTH, 654), label, "time", color, width=358, right=True)


def scenes(args, faces, report):
    settings = read(args.lab / "reference/settings.json")["cases"]
    scores = {side: read(args.lab / side / "scores.json") for side in PLAYERS}
    for family, (version, title, unit, _) in CLIPS.items():
        label = f"{family}-{version}"
        cameras = {}
        events = {}
        for side in PLAYERS:
            folder = args.lab / side / label
            cameras[side] = [folder / "pictures" / f"{key}.jpg" for key in judge["pictures"](folder)]
            assert len(cameras[side]) == LAST
            events[side] = timeline(family, scores[side][label])
        if family == "drag":
            frame = page(faces, "Can SDCP get past the start screen?",
                         "Six familiar games. Two ways to explain each one.",
                         "8 SECONDS INTO EACH RUN")
            panels(frame, faces, cameras, 8 * FPS)
            text(ImageDraw.Draw(frame), faces, (36, 665),
                 "SDCP now reads the start command and checks the screen before playing.", "body")
            yield frame, 100

        wording = "A" if version == 1 else "B"
        sentence = settings[label]["controls"].split(". ")[0].rstrip(".") + "."
        base = page(faces, title, f"“{sentence}”", f"WORDING {wording}    /    4× REPLAY")
        for tick in range(4, LAST + 1, SPEED):
            frame = base.copy()
            draw = ImageDraw.Draw(frame)
            panels(frame, faces, cameras, tick)
            for side, (x, _, color) in PLAYERS.items():
                status(draw, faces, x, tick, unit, events[side], report["results"][label][side], color)
            draw.rectangle((36, 684, 1044, 688), LINE)
            draw.rectangle((36, 684, 36 + round(1008 * tick / 600), 688), LIME)
            text(draw, faces, (1244, 694), f"{tick / FPS:.1f} s   /   30 s", "label", MUTED, right=True)
            yield frame, 12 if tick in (4, LAST) else 1
    yield summary(faces, report), 150


def summary(faces, report):
    old, new = (report["totals"][side] for side in PLAYERS)
    frame = page(faces, f"Revised SDCP made progress in {new['scored']} of 12 rounds",
                 "Each row counts what happened on screen. Opening a game earns no credit.",
                 "BOTH WORDINGS    /    30 SECONDS PER RUN")
    draw = ImageDraw.Draw(frame)
    headings = ((425, "A"), (880, "B"))
    columns = (("reference", 199), ("trial", 359))
    for x, word in headings:
        text(draw, faces, (x, 194), f"WORDING {word}", "label", MUTED)
        for side, offset in columns:
            title = "#397" if side == "reference" else "REVISED"
            text(draw, faces, (x + offset, 194), title, "label", PLAYERS[side][2], right=True)
    draw.line((832, 175, 832, 524), fill=LINE, width=2)
    for i, (family, (_, _, _, unit)) in enumerate(CLIPS.items()):
        y = 246 + 54 * i
        draw.line((36, y - 37, 1244, y - 37), fill=LINE, width=2)
        text(draw, faces, (36, y), unit, "body")
        for version, (x, _) in enumerate(headings, 1):
            pair = report["results"][f"{family}-{version}"]
            for side, offset in columns:
                value = str(pair[side]["count"])
                text(draw, faces, (x + offset, y), value, "name", PLAYERS[side][2], right=True)
    draw.rectangle((36, 554, 1244, 672), MATTE)
    for x, field, name in ((60, "entries", "Rounds started"), (680, "scored", "Rounds with progress")):
        text(draw, faces, (x, 595), name, "body", MUTED)
        text(draw, faces, (x, 645), f"{old[field]} of 12", "number", SKY)
        text(draw, faces, (x + 144, 642), "to", "body", MUTED)
        text(draw, faces, (x + 196, 645), f"{new[field]} of 12", "number", LIME)
    return frame


def render(args):
    report = judge["compare"](args, write=False)
    assert report == read(args.lab / "comparison.json")
    assert len(report["results"]) == 12 and report["steps"] == 3576
    faces = fonts(args.benchmarks)
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        movie = Path(tmp) / "rounds.mp4"
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1280x720", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(movie)]
        frames = 0
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as stream:
                for frame, repeat in scenes(args, faces, report):
                    raw = frame.tobytes()
                    for _ in range(repeat):
                        stream.write(raw)
                    frames += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        args.output.hardlink_to(movie)
    return dict(size=SIZE, frames=frames, fps=FPS, seconds=frames / FPS, speed=SPEED,
                bytes=args.output.stat().st_size, sha256=digest(args.output),
                comparison=digest(args.lab / "comparison.json"), sources={
                    side: {f: digest(args.lab / side / f) for f in ("scores.json", "settings.json", "replay.json")}
                    for side in PLAYERS})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("lab", "benchmarks", "output"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode) or options.output.exists():
        cli.error("Use python -I -B with assertions and a fresh output path")
    print(json.dumps(render(options), indent=2))
