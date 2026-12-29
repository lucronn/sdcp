"""Cut a synchronized film from the tall Snake cameras and score all three pairs.

python -I -B film.py LAB BENCHMARKS SITE_FONTS OUTPUT.mp4
"""

from argparse import ArgumentParser, RawDescriptionHelpFormatter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


FPS = 20
LAST = 11996
SIZE = (1360, 1060)
PAPER, INK, BLUE = "#f6f8fc", "#152940", "#194fc8"
QUIET, RULE = "#425a71", "#cbd6e2"
SIDES = {"parent": (52, "Previous player", INK), "trial": (708, "Tail planner", BLUE)}
COURSES = {"tall": "Tall board", "wide": "Wide board", "fresh": "Fresh seed"}


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Changed camera evidence at {path}")
    return data


class Camera:
    """An authenticated crop of the 400-pixel playfield, indexed by organizer frame."""

    def __init__(self, folder, card, ref, reader):
        files = {name: checked(folder / name, card["evidence"][name]) for name in ref.FILES}
        game = json.loads(files["practice.json"])
        assert game["notebook_sha256"] == card["notebook"] and game["seed"] == card["seed"]
        self.rows = list(map(json.loads, files["turns.jsonl"].splitlines()))
        self.timeline = ref.check_turns(self.rows, json.loads(files["pictures.json"]), game)
        self.folder = folder / "pictures"
        self.card = card
        self.viewport = card["settings"]["viewport"]
        assert self.viewport == [600, 800]
        self.board = reader.board
        # Recount the displayed scores from all original photographs before editing.
        totals = reader.count(self.timeline, self.jpeg, self.viewport)
        assert all(json.loads(json.dumps(value)) == card[key] for key, value in totals.items())

    def jpeg(self, digest):
        return checked(self.folder / (digest + ".jpg"), digest)

    @lru_cache(maxsize=24)
    def body(self, digest):
        return self.board(self.jpeg(digest), self.viewport)[0]

    def cells(self, tick):
        return self.body(self.timeline[tick])

    def head(self, tick):
        body = self.cells(tick)
        if len(body) == 1:
            return next(iter(body))
        if tick <= 4:
            return None
        added = body - self.cells(tick - 4)
        if len(added) == 1:
            return next(iter(added))
        return None

    @lru_cache(maxsize=8)
    def crop(self, digest):
        with Image.open(BytesIO(self.jpeg(digest))) as photo:
            field = photo.convert("RGB").crop((100, 200, 500, 600))
            return field.resize((600, 600), Image.Resampling.BICUBIC)

    def view(self, tick, marker):
        field = self.crop(self.timeline[tick]).copy()
        pen = ImageDraw.Draw(field)
        head = self.head(tick)
        if head is not None:
            x, y = (24 * i + 12 for i in head)
            pen.ellipse((x-9, y-9, x+9, y+9), fill="white", outline="#142337", width=2)
        if marker is not None:
            x, y = (24 * i + 12 for i in marker)
            pen.rectangle((x-12, y-12, x+11, y+11), outline="#ffbf3e", width=3)
        return field


def load(lab, benchmarks):
    judge = run_path(str(Path(__file__).with_name("compare.py")))
    ref = judge["referee"](benchmarks)
    plan = judge["frozen"](lab, ref)
    report = json.loads((lab / "comparison.json").read_bytes())
    assert judge["digest"](lab / "freeze.json") == report["freeze_sha256"]
    assert report["eligible"] and report["notebooks"] == plan["notebooks"]
    assert report["cases"].keys() == COURSES.keys()
    for name, pair in report["cases"].items():
        for role in SIDES:
            card = pair[role]
            assert card["notebook"] == plan["notebooks"][role]
            assert card["seed"] == plan["cases"][name]["seed"]
            assert (card["turns"], card["pictures"], card["receipts"]) == (2999, LAST, 2998)
            assert card["pickups"] == len(card["events"]) and card["pictured_resets"] == len(card["resets"])
        decision = judge["decision"](name, pair["parent"], pair["trial"])
        assert all(pair[key] == value for key, value in decision.items())
    assert report["passed"] == all(pair["passed"] for pair in report["cases"].values())

    tall = report["cases"]["tall"]
    reader = ref.module(benchmarks / "growing-trail/measure_trail.py", ref.READER)
    cameras = {role: Camera(lab / "tall" / role, tall[role], ref, reader) for role in SIDES}
    left, right = cameras.values()
    _, prefix = ref.prefix(left.card, right.card, left.rows, right.rows, left.timeline, right.timeline)
    assert prefix == tall["prefix"]
    return report, cameras


def clock(tick):
    minutes, rem = divmod(tick, 60 * FPS)
    return f"{minutes}:{rem / FPS:05.2f}"


def first_turn(cameras, pivot):
    """Label a delayed turn only when the shared step and the two exits are visible."""
    if not pivot or pivot < 8 or pivot + 8 > LAST:
        return None
    left, right = cameras.values()
    if any(left.timeline[t] != right.timeline[t] for t in range(pivot, pivot + 5)):
        return None
    previous = left.head(pivot)
    common = left.head(pivot + 4)
    if previous is None or common is None:
        return None
    names = {(1, 0): "right", (24, 0): "left", (0, 1): "down", (0, 24): "up"}
    straight = names.get(tuple((a - b) % 25 for a, b in zip(common, previous)))
    if not straight:
        return None
    exits = []
    for camera in cameras.values():
        head = camera.head(pivot + 8)
        if head is None:
            return None
        direction = names.get(tuple((a - b) % 25 for a, b in zip(head, common)))
        row = camera.rows[pivot // 4 - 1]
        expected = row["key"] or "Arrow" + straight.title()
        if not direction or expected != "Arrow" + direction.title():
            return None
        exits.append(direction)
    return exits if exits[0] != exits[1] else None


def crossing(camera, start, end):
    """Find an observed tail departure followed by the head entering that same square."""
    departures = {}
    for tick in range(start, end, 4):
        before, after = camera.cells(tick - 4), camera.cells(tick)
        head = camera.head(tick)
        if len(before) < 12 or len(after) < len(before) or head is None:
            departures.clear()
            continue
        left = departures.pop(head, None)
        if left and 12 <= tick - left <= 44:
            return left, tick, head
        removed = before - after
        if len(removed) == 1:
            cell, = removed
            departures[cell] = tick
    return None


def reset_clip(cameras, tick, cutoff):
    """Show whichever side resets first after the fork, including a simultaneous reset."""
    sides = {"left": cameras["parent"], "right": cameras["trial"]}
    lengths = {side: len(camera.cells(tick)) for side, camera in sides.items()}
    title = "Just before the reset"
    line = "Both games are still on the same clock."
    for frame in range(max(cutoff, tick - 60), tick - 4):
        yield frame, 1, title, line, None
    if lengths["left"] == lengths["right"] == 1:
        warning = "Watch both snakes."
        title_after = "Both players reset"
        line = "Both snakes shrink to a single square."
    else:
        side = "left" if lengths["left"] == 1 else "right"
        other = "right" if side == "left" else "left"
        before = len(sides[side].cells(tick - 1))
        warning = f"Watch the snake on the {side}."
        title_after = f"A reset on the {side}"
        line = f"The {side} snake dropped from {before} squares to 1. The {other} had {lengths[other]}."
    yield tick - 4, 34, title, warning, None
    yield tick, 54, title_after, line, None
    for frame in range(tick + 1, min(tick + 45, LAST)):
        yield frame, 1, title_after, line, None


def timeline(cameras, pair):
    """Only pauses and cuts change playback. Both panels always use the same timestamp."""
    pivot = pair["prefix"]["first_changed_action"]
    turn = first_turn(cameras, pivot)
    chosen = pivot if turn else 60
    reset = min((e["frame"] for role in SIDES for e in pair[role]["resets"]
                 if chosen + 16 <= e["frame"] < LAST), default=None)
    title = "Can Snake plan around its own tail?"
    intro = "White dots mark the heads. Red squares are food."
    start = max(4, chosen - 48)
    for tick in range(start, chosen):
        repeat = 49 - (chosen - start) if tick == start else 1
        yield tick, repeat, title, intro, None
    method = "The new player uses past head positions to predict when squares open."
    if turn:
        title = "The first different move"
        yield pivot, 54, "Both players see the same board", method, None
        yield pivot + 4, 48, title, "They chose different moves. One step was already in motion.", None
        line = f"The previous player goes {turn[0]}. The tail planner goes {turn[1]}."
        yield pivot + 8, 42, title, line, None
    else:
        line = method
        yield chosen, 60, title, line, None
    cutoff = min(chosen + 49, reset - 7 if reset else LAST)
    for tick in range(chosen + 9 if turn else chosen + 1, cutoff):
        yield tick, 1, title, line, None

    # Keep the game clock moving forward through cuts. An early reset may
    # leave room for the tail example only after that reset.
    end = reset - 96 if reset else LAST - 80
    example = crossing(cameras["trial"], max(chosen + 80, end - 1440), end)
    scenes = []
    if reset:
        scenes.append((reset, "reset"))
        if not example:
            example = crossing(cameras["trial"], reset + 80, LAST - 80)
    if example:
        scenes.append((example[0], "release"))
    for tick, kind in sorted(scenes):
        if kind == "release":
            left, entered, square = example
            title = "Watch one square on the right"
            line = "The gold box marks the end of the moving tail."
            yield left - 4, 48, title, line, square
            yield left, 38, title, "The tail moves out. That square is open.", square
            for frame in range(left + 1, entered):
                yield frame, 1, title, "Watch the white dot approach the opening.", square
            line = f"The head enters the same square {(entered - left) / FPS:.1f} seconds later."
            yield entered, 52, title, line, square
            for frame in range(entered + 1, entered + 33):
                yield frame, 1, title, line, square
        else:
            yield from reset_clip(cameras, tick, cutoff)
    if not scenes:
        for tick in range(max(cutoff, LAST - 11 * FPS), LAST):
            yield tick, 1, "The closing seconds", intro, None
    yield LAST, 54, "The last camera frame", "Each player had ten minutes on the tall board.", None


def fonts(folder):
    styles = {"meta": ("barlow-semibold", 29), "title": ("dm-sans-bold", 55),
              "name": ("dm-sans-bold", 36), "copy": ("dm-sans", 32),
              "score": ("dm-sans-bold", 46), "detail": ("dm-sans", 30)}
    return {key: ImageFont.truetype(str(folder / (name + ".ttf")), size)
            for key, (name, size) in styles.items()}


def page(styles, stamp, title):
    image = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(image)

    def text(x, y, value, style, color=INK, width=1256, anchor="ls"):
        face = styles[style]
        assert face.getlength(value) <= width, value
        draw.text((x, y), value, color, font=face, anchor=anchor)

    text(52, 52, "SDCP   /   KAGGLE PRACTICE   /   SNAKE", "meta", BLUE, 680)
    text(1308, 52, stamp, "meta", QUIET, 570, "rs")
    text(50, 130, title, "title")
    draw.rectangle((52, 161, 1308, 165), RULE)
    return image, draw, text


def scene(cameras, styles, tick, repeat, title, line, marker):
    pace = "PAUSED" if repeat > 1 else "REAL TIME"
    image, draw, text = page(styles, f"TALL BOARD   /   {clock(tick)}   /   {pace}", title)
    draw.rectangle((52, 161, 52 + round(1256 * tick / LAST), 165), BLUE)
    for role, (x, label, color) in SIDES.items():
        camera = cameras[role]
        length = len(camera.cells(tick))
        food = sum(e["confirmed_frame"] <= tick for e in camera.card["events"])
        resets = sum(e["frame"] <= tick for e in camera.card["resets"])
        text(x, 224, label, "name", color, 354)
        text(x + 600, 224, f"Length {length}", "name", color, 242, "rs")
        image.paste(camera.view(tick, marker if role == "trial" else None), (x, 252))
        text(x, 909, f"Food pickups   {food}", "detail", QUIET, 330)
        text(x + 600, 909, f"Resets   {resets}", "detail", QUIET, 208, "rs")
    draw.line((52, 946, 1308, 946), RULE, 2)
    text(52, 1017, line, "copy")
    return image


def summary(styles, report):
    image, draw, text = page(styles, "10 MINUTES PER PLAYER PER COURSE", "Three paired games")
    for role, (x, label, color) in SIDES.items():
        text(x, 247, label, "name", color)
        for offset, name in ((0, "Course"), (240, "Food"), (377, "Peak"), (500, "Resets")):
            text(x + offset, 337, name, "detail", QUIET, 180)
        for i, (key, name) in enumerate(COURSES.items()):
            y = 446 + 149 * i
            draw.line((x, y-76, x+600, y-76), RULE, 2)
            text(x, y, name, "copy", INK, 228)
            card = report["cases"][key][role]
            for offset, field in ((240, "pickups"), (377, "maximum_body"), (500, "pictured_resets")):
                text(x + offset, y, str(card[field]), "score", color, 100)
    draw.line((52, 829, 1308, 829), RULE, 2)
    count = sum(case["passed"] for case in report["cases"].values())
    text(52, 909, f"The tail planner met the practice targets on {count} of 3 courses.", "name")
    text(52, 986, "Food counts confirmed pickups. Peak is the longest visible body.", "copy", QUIET)
    return image


def render(lab, benchmarks, font_folder, output):
    report, cameras = load(lab, benchmarks)
    styles = fonts(font_folder)
    total, pauses = 0, []
    with TemporaryDirectory(dir=output.parent) as tmp:
        movie = Path(tmp) / "snake.mp4"
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(movie)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            for item in timeline(cameras, report["cases"]["tall"]):
                tick, repeat, title, line, marker = item
                frame = scene(cameras, styles, *item).tobytes()
                if repeat > 1:
                    photos = {side: camera.timeline[tick] for side, camera in cameras.items()}
                    pauses.append(dict(at=total / FPS, game_frame=tick, title=title, caption=line,
                                       marker=marker, jpeg_sha256=photos))
                for _ in range(repeat):
                    encoder.stdin.write(frame)
                total += repeat
            results = summary(styles, report).tobytes()
            for _ in range(6 * FPS):
                encoder.stdin.write(results)
            total += 6 * FPS
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=total, fps=FPS, size=SIZE, seconds=total / FPS, pauses=pauses, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest(), freeze_sha256=report["freeze_sha256"],
                comparison_sha256=sha256((lab / "comparison.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for name in ("lab", "benchmarks", "fonts", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.benchmarks, args.fonts, args.output), indent=2))
