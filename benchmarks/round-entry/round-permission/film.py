"""Show the TWHOLS opening and the first differing NOTTURN action on matched boards."""
from argparse import ArgumentParser
from functools import cache
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


READER = "05d52e7123999d5d93c8f6c5ff384f307e6c5bc876a27c1774a186fd9c34e6cf"
HEADS = "0efba02bcc50758d095f1837045f38db1bc6f18a2aaac8930c0ad839c4b050d7"
FPS, SIZE = 20, (1440, 810)
LAST_FRAME = 60 * FPS - 4


def load_study(bench, root):
    path = bench / "round-entry/short-press/film.py"
    assert sha256(path.read_bytes()).hexdigest() == READER
    spec = spec_from_file_location("short_press", path)
    reader = module_from_spec(spec)
    spec.loader.exec_module(reader)

    def read(name, pin):
        return json.loads(reader.checked((root / name).read_bytes(), pin))

    outcome = json.loads((root / "outcome.json").read_bytes())
    freeze = read("freeze.json", outcome["freeze"])
    summary = read("summary.json", outcome["summary"])
    plan = read("registration.json", summary["registration"])
    players = freeze["players"]
    assert players == summary["players"] == outcome["players"] == plan["players"]
    assert plan["freeze"] == summary["freeze"] == outcome["freeze"]
    assert plan["heads"] == summary["heads"] == freeze["heads"]
    assert reader.REVISIONS[players["parent"]] == 50
    assert freeze["heads"] == HEADS
    assert players["candidate"] == "2c12c0f7bc73d7ff77667ac151473fc83951a39cb9a8752dc854af02d5e07ea7"
    reader.REVISIONS[players["candidate"]] = 57
    return reader, summary, plan, outcome["summary"]


def footage(reader, root, summary, case):
    name = case["game"]
    game = summary["games"][name]
    comparison = game["comparison"]
    change = comparison["first_difference"]
    focus = 4 if name == "twhols" or change is None else change
    assert focus in range(4, LAST_FRAME + 1, 4)
    end = min(focus + 4 * FPS, LAST_FRAME)
    # Split the opening pause when the difference comes after a shared start.
    pauses = [(4, 4 * FPS)] if focus == 4 else [(4, 2 * FPS), (focus, 2 * FPS)]
    reader.OPENING = pauses + [(tick, 2) for tick in range(focus + 1, end + 1)]
    reports = {}
    for role in reader.ROLES:
        path = root / "episodes" / name / f"{role}.json"
        reports[role] = json.loads(reader.checked(path.read_bytes(), game["live"][role]["report"]))
    peak = max(report["recorded"]["scores"]["60"]["frame"] for report in reports.values())
    score_tick = peak if peak > end else LAST_FRAME
    score_hold = 15 * FPS - sum(duration for _, duration in reader.OPENING)
    timeline = reader.OPENING + [(score_tick, score_hold)]
    instruction = case["registry"]["controls"].splitlines()[0].removeprefix("Space is the only button. ")
    scene = dict(instruction=instruction, seed=case["seed"], first_difference=change,
                 focus_frame=focus, last_motion_frame=end, score_hold_s=score_hold / FPS)
    frames = {}
    for role, key in zip(reader.ROLES, ("left_action", "right_action"), strict=True):
        player, frames[role] = reader.episode(root, summary, case, role, reports[role], score_tick)
        reply = player["first_reply"]
        if focus > 4:
            tool, params = comparison[key]
            reply = dict(tool=tool, params=params)
        player["focus_reply"] = reply
        player["focus_sha256"] = sha256(frames[role][focus]).hexdigest()
        scene[role] = player
    for tick, _ in pauses:
        assert frames["parent"][tick] == frames["candidate"][tick]
    return scene, frames, timeline


def action(reply):
    if reply["tool"] == "skip":
        return "Skip"
    assert reply["tool"] == "press_key"
    params = reply["params"]
    return f"{params['key']} for {params.get('hold_ms', 100)} ms"


def draw_scene(fonts, name, scene, frames, timeline, pipe):
    background, ink, muted = "#121d28", "#f6f7f6", "#bfccd6"
    canvas = Image.new("RGB", SIZE, background)
    draw = ImageDraw.Draw(canvas)

    @cache
    def typeface(size):
        return ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), size)

    def label(x, y, text, size, color=ink, right=False, width=640):
        font = typeface(size)
        assert font.getlength(text) <= width, text
        draw.text((x, y), text, font=font, fill=color, anchor="rt" if right else "lt")

    label(60, 30, f"SDCP     /     PRACTICE     /     {name.upper()}", 26, muted)
    instruction = scene["instruction"]
    split = instruction.index(", " if name == "twhols" else ". ") + 1
    label(57, 77, f"“{instruction[:split]}", 49, width=1320)
    label(57, 134, f"{instruction[split + 1:]}”", 49, width=1320)
    draw.line((60, 201, 1380, 201), "#43505d", width=2)
    sides = (("parent", 60, "#ffcf91"), ("candidate", 740, "#91e0cc"))
    for role, x, color in sides:
        label(x, 222, f"Revision {scene[role]['revision']}", 36, color)
    focus = scene["focus_frame"]
    tied = scene["parent"]["best_60s"] == scene["candidate"]["best_60s"]
    for index, (tick, duration) in enumerate(timeline):
        score = index == len(timeline) - 1
        if score:
            caption = "Tie" if tied else "Score comparison"
        elif tick > focus:
            caption = "Half speed"
        elif scene["first_difference"] is None:
            caption = "All 299 actions matched"
        elif tick == scene["first_difference"]:
            caption = "First different action"
        else:
            caption = "First action"
        draw.rectangle((600, 20, 1390, 66), fill=background)
        label(990, 30, caption, 26, muted, right=True, width=380)
        label(1020, 30, "/", 26, muted)
        label(1210, 30, f"Frame {tick}", 26, muted, right=True, width=165)
        label(1240, 30, "/", 26, muted)
        label(1380, 30, f"{tick / FPS:.2f} s", 26, muted, right=True, width=115)
        for role, x, color in sides:
            player = scene[role]
            with Image.open(BytesIO(frames[role][tick])) as image:
                assert image.size == (640, 400)
                canvas.paste(image, (x, 278))
            draw.rectangle((x, 695, x + 640, 790), fill=background)
            if score:
                points = player["best_60s"]
                left = "Best in 60 s"
                right = "1 pt" if points == 1 else f"{points} pts"
            else:
                left = f"At {min(tick, focus) / FPS:.2f} s"
                right = action(player["first_reply" if tick == 4 else "focus_reply"])
            label(x, 727, left, 32, muted, width=210)
            label(x + 640, 721, right, 41, color, right=True, width=420)
        data = canvas.tobytes()
        for _ in range(duration):
            pipe.write(data)


def render(bench, root, output):
    reader, summary, plan, pin = load_study(bench, root)
    games = {}
    with TemporaryDirectory(dir=output.parent) as scratch:
        movie = Path(scratch) / "film.mp4"
        command = [
            "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0",
            "-c:v", "libx264", "-threads", "1", "-crf", "16", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(movie),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for name in ("twhols", "notturn"):
                case = plan["games"][name]
                assert case["game"] == name
                games[name], frames, timeline = footage(reader, root, summary, case)
                draw_scene(bench.parent / "site/fonts", name, games[name], frames, timeline, encoder.stdin)
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, command)
        output.hardlink_to(movie)
    return dict(sha256=sha256(output.read_bytes()).hexdigest(), bytes=output.stat().st_size,
                summary=pin, fps=FPS, size=SIZE, seconds=15 * len(games), rate=0.5, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "evidence", "video_path"):
        cli.add_argument(name, type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    print(json.dumps(render(args.benchmarks, args.evidence, args.video_path), indent=2))
