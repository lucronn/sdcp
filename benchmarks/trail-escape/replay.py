"""Render the first divergence of the scored wide pair. Usage: replay.py WIDE OUTPUT.mp4"""

from argparse import ArgumentParser
from functools import cache, lru_cache
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

import compare


FONTS = next(folder for root in Path(__file__).resolve().parents
             for folder in (root / "demos/dashboard/fonts", root / "site/fonts")
             if (folder / "barlow-semibold.ttf").is_file())
FPS = 20
SIZE = (1280, 960)
INK, QUIET, EDGE, PAPER = "#172b43", "#455e75", "#c9d4de", "#f6f8fb"
SIDES = (("control", "Previous agent", 44, "#a94812"), ("trial", "Trial agent", 656, "#006858"))
MOVES = {"right": (1, 0), "down": (0, 1), "left": (-1, 0), "up": (0, -1)}


@cache
def font(size, display=True):
    return ImageFont.truetype(str(FONTS / ("barlow-semibold.ttf" if display else "dm-sans.ttf")), size)


def recording(folder, result):
    files = {name: (folder / name).read_bytes() for name in compare.FILES}
    if {name: compare.digest(data) for name, data in files.items()} != result["evidence"]:
        raise ValueError(f"Changed recording in {folder}")
    rows = list(map(json.loads, files["turns.jsonl"].splitlines()))
    packets = json.loads(files["pictures.json"])
    run = json.loads(files["practice.json"])
    timeline = compare.check_turns(rows, packets, run)
    if (run["notebook_sha256"] != result["notebook"] or run["game_s"] != 600
            or result["settings"]["viewport"] != [800, 600]
            or result["pictured_resets"] != len(result["resets"]) or result["pickups"] != len(result["events"])):
        raise ValueError(f"Inconsistent run identity or totals in {folder}")
    return rows, timeline


def load(wide):
    report = json.loads((wide / "comparison.json").read_bytes())
    if (report.get("eligible") is not True or report["board"] != "wide"
            or report["scorer_sha256"] != compare.digest(Path(compare.__file__).read_bytes())):
        raise ValueError("Expected an eligible wide comparison from this scorer")
    control, trial = report["control"], report["trial"]
    if any(report[key] != value for key, value in compare.decision(control, trial).items()):
        raise ValueError("Results disagree with the recorded decision")
    before, left = recording(wide / "parent", control)
    after, right = recording(wide / "trial", trial)
    index, prefix = compare.prefix(control, trial, before, after, left, right)
    if index is None or prefix != report["prefix"]:
        raise ValueError("Unconfirmed first changed action")
    paths = []
    for folder, stream in (("parent", left), ("trial", right)):
        images = {key: wide / folder / "pictures" / f"{key}.jpg" for key in set(stream.values())}
        for key, path in images.items():
            if compare.digest(path.read_bytes()) != key:
                raise ValueError(f"Camera digest mismatch for {path}")
        paths.append({tick: images[key] for tick, key in stream.items()})
    return report, paths, (before[index], after[index])


def crop(jpeg):
    with Image.open(BytesIO(jpeg)) as image:
        if image.size != (800, 600):
            raise ValueError("Unexpected wide camera dimensions")
        board = image.convert("RGB").crop((200, 100, 600, 500))
    # Same 25 by 25 cell-center samples as the published picture reader.
    cells = set()
    for y in range(25):
        for x in range(25):
            red, green, blue = board.getpixel((16 * x + 8, 16 * y + 8))
            if green > max(red, blue) + 55:
                cells.add((x, y))
    return board.resize((580, 580), Image.Resampling.BICUBIC), cells


@lru_cache(maxsize=10)
def picture(path):
    jpeg = path.read_bytes()
    if compare.digest(jpeg) != path.stem:
        raise ValueError(f"Camera digest mismatch for {path}")
    return crop(jpeg)


def move(cell, delta):
    return (cell[0] + delta[0]) % 25, (cell[1] + delta[1]) % 25


def reachable(first, blocked):
    seen = {first}
    pending = [first]
    while pending:
        cell = pending.pop()
        for delta in MOVES.values():
            neighbor = move(cell, delta)
            if neighbor not in blocked and neighbor not in seen:
                seen.add(neighbor)
                pending.append(neighbor)
    return len(seen)


def explain(paths, pivot, actions):
    # One straight step was already committed. Confirm it and both resulting
    # moves from photographed head positions before labeling the frozen boards.
    captions = []
    common_step = None
    for stream, action in zip(paths, actions, strict=True):
        previous, body, next_body, turned = [picture(stream[pivot + offset])[1] for offset in (-4, 0, 4, 8)]
        head, = body - previous
        committed, = next_body - body
        first, = turned - next_body
        if common_step is not None and committed != common_step:
            raise ValueError("The agents did not share the committed step")
        common_step = committed
        if first in body:
            raise ValueError("The observed step is occupied in the decision picture")
        direction, = [name for name, delta in MOVES.items() if move(committed, delta) == first]
        if action["tool"] == "press_key":
            if action["key"] != "Arrow" + direction.title():
                raise ValueError("The applied turn does not match the requested arrow")
            verb = "Turns"
        else:
            if move(head, MOVES[direction]) != committed:
                raise ValueError("The original heading changed on a skip")
            verb = "Continues"
        count = reachable(first, body | {committed})
        captions.append(f"{verb} {direction}   ·   {count} reachable cells")
    return captions


def clock(frame):
    minutes, remainder = divmod(frame, FPS * 60)
    return f"{minutes}:{remainder / FPS:05.2f}"


def scene(boards, frame, headline, captions, paused=False):
    page = Image.new("RGB", SIZE, PAPER)
    pen = ImageDraw.Draw(page)
    pen.text((44, 44), "SNAKE   /   LOCAL PRACTICE", QUIET, font(28), anchor="lm")
    stamp = ("Paused at " if paused else "") + clock(frame)
    pen.text((1236, 44), stamp, QUIET, font(30), anchor="rm")
    pen.text((42, 110), headline, INK, font(50), anchor="lm")
    pen.line((44, 160, 1236, 160), fill=EDGE, width=2)
    for (_, label, x, color), (board, body), caption in zip(SIDES, boards, captions, strict=True):
        pen.text((x, 209), label, color, font(38), anchor="lm")
        pen.text((x + 580, 209), f"Length {len(body)}", INK, font(36), anchor="rm")
        page.paste(board, (x, 254))
        pen.text((x, 887), caption, INK, font(32), anchor="lm")
    return page


def results(report):
    page = Image.new("RGB", SIZE, PAPER)
    pen = ImageDraw.Draw(page)
    pen.text((64, 83), "SNAKE   /   LOCAL PRACTICE", QUIET, font(30), anchor="lm")
    pen.text((60, 174), "Full ten-minute results", INK, font(72), anchor="lm")
    metrics = (("Resets", "pictured_resets"), ("Peak length", "maximum_body"), ("Food pickups", "pickups"))
    for x, (key, name, _, color) in zip((730, 1080), SIDES, strict=True):
        pen.text((x, 327), name, color, font(42), anchor="mm")
        for i, (_, metric) in enumerate(metrics):
            pen.text((x, 455 + i * 150), str(report[key][metric]), color, font(72), anchor="mm")
    for i, (label, _) in enumerate(metrics):
        y = 455 + i * 150
        pen.line((64, y - 75, 1216, y - 75), fill=EDGE, width=2)
        pen.text((64, y), label, INK, font(42, False), anchor="lm")
    return page


def progress(result, tick):
    pickups = sum(event["confirmed_frame"] <= tick for event in result["events"])
    resets = sum(event["frame"] <= tick for event in result["resets"])
    return f"Food pickups   {pickups}     ·     Resets   {resets}"


def frames(report, paths, actions):
    pivot = report["prefix"]["first_changed_action"]
    choices = explain(paths, pivot, actions)
    reset = report["fork"]["control"]["next_reset"]
    start, stop = pivot - 3 * FPS, pivot + 7 * FPS
    if reset and pivot < reset["frame"] < stop:
        tick = reset["frame"]
        if (paths[0][tick].stem != reset["after"] or paths[0][tick - 1].stem != reset["before"]
                or len(picture(paths[0][tick])[1]) != 1
                or len(picture(paths[0][tick - 1])[1]) != reset["previous_length"]):
            raise ValueError("Unconfirmed reset")
    for tick in range(start, stop):
        boards = [picture(stream[tick]) for stream in paths]
        captions = [progress(report[key], tick) for key, *_ in SIDES]
        if tick < pivot:
            title = "Both agents follow the same path"
        elif reset and tick >= reset["frame"]:
            title = f"The previous agent resets at {clock(reset['frame'])}"
        else:
            title = "The first different move"
            captions = choices
        if tick == pivot:
            paused = scene(boards, tick, "One more step before the turn takes effect", choices, paused=True)
            for _ in range(3 * FPS):
                yield paused
        yield scene(boards, tick, title, captions)
    final = results(report)
    for _ in range(4 * FPS):
        yield final


def render(wide, output):
    report, streams, actions = load(wide)
    with TemporaryDirectory(dir=output.parent) as folder:
        video = Path(folder) / "replay.mp4"
        command = [
            "ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-video_size", f"{SIZE[0]}x{SIZE[1]}", "-framerate", str(FPS), "-i", "-",
            "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(video),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for page in frames(report, streams, actions):
                encoder.stdin.write(page.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise subprocess.CalledProcessError(encoder.returncode, command)
        video.replace(output)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("wide", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.wide, args.output)
