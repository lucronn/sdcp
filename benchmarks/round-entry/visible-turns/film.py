"""Compare the first changed turn and best 60-second scores on a familiar NOTTURN board."""
from argparse import ArgumentParser
from functools import cache
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageFont


READER = "05d52e7123999d5d93c8f6c5ff384f307e6c5bc876a27c1774a186fd9c34e6cf"
SOURCE = "37388b9bf120ff15efe08f2adc06cc691a6292757b1a16c5bf66aae50c83d4fa"
R58 = "1cfd98e53d1e3a76611ef86494edd12f8a7b70b3a826cbf59e2c79ab28585a47"
R59 = "2de6925166c1d304edd29da011938f5493c6789a193c8377e63ca624f0b4090d"
FPS, SIZE = 20, (1440, 810)
SIDES = (("r58", 60, "#ffcf91"), ("r59", 740, "#91e0cc"))
# Native coordinates of the left link and the bright marks on the two measured images.
# Pin both JPEGs so these overlays cannot be reused on a different picture.
DETAIL = {
    133: ("04f2006c390606cf9a35e3f2fd70e43e68717566a2ba61aa4254f83b11b55807", 137, 262, 317),
    136: ("a92071265d5f601c85e7529e490f5fb1772fce7c58afb3e13265fa00adee0e82", 133, 254, 313),
}


def reader_for(benchmarks):
    path = benchmarks / "round-entry/short-press/film.py"
    assert sha256(path.read_bytes()).hexdigest() == READER
    spec = spec_from_file_location("short_press", path)
    reader = module_from_spec(spec)
    spec.loader.exec_module(reader)
    reader.REVISIONS.update({R58: 58, R59: 59})
    reader.OPENING = [(frame, 1) for frame in range(1, 1196)]
    return reader


def recording(reader, root, notebook, pin=None):
    raw = (root / "summary.json").read_bytes()
    if pin is not None:
        reader.checked(raw, pin)
    summary = json.loads(raw)
    plan = json.loads(reader.checked((root / "registration.json").read_bytes(), summary["registration"]))
    assert plan["players"] == summary["players"] and plan["players"]["candidate"] == notebook
    assert plan["freeze"] == summary["freeze"]
    case = plan["games"]["notturn"]
    assert case["game"] == "notturn" and case["seed"] == 710599080
    assert "Turn & Speed up" in case["registry"]["controls"]
    folder = root / "episodes/notturn"
    arm = summary["games"]["notturn"]["live"]["candidate"]
    report = json.loads(reader.checked((folder / "candidate.json").read_bytes(), arm["report"]))
    assert arm["archive"] == report["archive"] and report["recorded"]["receipts"] == 298
    player, frames = reader.episode(root, summary, case, "candidate", report, 1196)
    records = {}
    with tarfile.open(folder / "candidate.tar.xz", "r|xz") as archive:
        for item in archive:
            if item.name in ("candidate/turns.jsonl", "candidate/pictures.json"):
                name = Path(item.name).name
                records[name] = reader.checked(archive.extractfile(item).read(), report["recorded"]["evidence"][name])
    turns = list(map(json.loads, records["turns.jsonl"].splitlines()))
    pictures = json.loads(records["pictures.json"])
    assert len(turns) == len(pictures) == 299
    actions = {}
    decisions = {}
    for i, (turn, picture) in enumerate(zip(turns, pictures, strict=True), 1):
        tick = turn["frame"]
        assert tick == picture["frame"] == i * 4
        assert turn["image_sha256"] == picture["image"] == sha256(frames[tick]).hexdigest()
        if i > 1:
            receipt = turn["previous"]
            assert receipt["ok"] and receipt["tool"] == actions[tick - 4][0] and receipt["frame"] == tick
        actions[tick] = [turn["tool"], turn["params"]]
        if tick in (136, 140):
            decisions[tick] = dict(keys=picture["held"]["keys"], reply=actions[tick])
    player.update(summary=sha256(raw).hexdigest(), registration=summary["registration"],
                  freeze=plan["freeze"], decisions=decisions)
    return player, frames, actions


def marker(jpeg):
    """Find the compact dark piece below the score band on the player's half-size grid."""
    with Image.open(BytesIO(jpeg)) as image:
        image.draft("RGB", (320, 200))
        red, green, blue = image.convert("RGB").resize((320, 200), Image.Resampling.BILINEAR).split()
    high = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    mask = high.point(lambda p: 255 if p < 132 else 0)
    mask.paste(0, (0, 0, 320, 33))
    bounds = mask.getbbox()
    if bounds:
        left, top, right, bottom = bounds
        if 6 <= right - left <= 16 and 5 <= bottom - top <= 16:
            return left + right - 1, top + bottom - 1


def footage(benchmarks, evidence):
    reader = reader_for(benchmarks)
    prior = benchmarks / "round-entry/steering-return"
    outcome = json.loads(reader.checked((prior / "outcome.json").read_bytes(), SOURCE))
    old, before, first = recording(reader, prior / "fresh-1", R58, outcome["summaries"]["fresh-1"])
    new, after, second = recording(reader, evidence / "known-1", R59)
    freeze = json.loads(reader.checked((evidence / "freeze.json").read_bytes(), new["freeze"]))
    assert freeze["source"] == SOURCE and freeze["players"]["candidate"] == R59
    raw = (evidence / "known-1/visual.json").read_bytes()
    visual = json.loads(raw)
    assert visual["player"] == R59 and visual["registration"] == new["registration"]
    assert visual["replayed"]["notturn"] == 299
    event = visual["events"]["notturn"][0]
    change = next(t for t in first if first[t] != second[t])
    assert change == event["frame"] == 136 and first[change] == event["baseline"] == ["skip", {}]
    assert first[140] == second[change] == event["reply"] == ["press_key", {"key": "Space", "hold_ms": 400}]
    assert event["side"] == event["pull"] == -1 and event["hold"] == 8
    assert old["decisions"][136]["keys"] == new["decisions"][136]["keys"] == []
    assert old["decisions"][140]["keys"] == [] and new["decisions"][140]["keys"] == ["Space"]
    assert all(before[t] == after[t] for t in range(1, change + 1))
    gaps = {}
    for tick, (pin, crossing, _, _) in DETAIL.items():
        reader.checked(after[tick], pin)
        gaps[tick] = crossing - marker(after[tick])[1]
    assert gaps == {133: 40, 136: 32} and event["gap"] == gaps[136] / 76
    # Show a visible separation during the following three seconds on the same clock.
    samples = []
    for tick in range(141, 197):
        left, right = marker(before[tick]), marker(after[tick])
        if left and right:
            samples.append((abs(left[0] - right[0]), tick, left, right))
    separation, tick, left, right = max(samples)
    assert separation > 0
    scene = dict(seed=710599080, r58=old, r59=new, visual=sha256(raw).hexdigest(),
                 first_difference=change, matching_replies=change // 4 - 1, event=event,
                 gaps_px=gaps, detail_sha256={t: row[0] for t, row in DETAIL.items()},
                 followup=dict(frame=tick, r58=left, r59=right, horizontal_px=separation))
    return scene, {"r58": before, "r59": after}, {"r58": first, "r59": second}


def timeline(followup):
    return [
        ("opening", 96, 24), *(("opening", t, 2) for t in range(97, 133)),
        ("detail", 136, 110), ("turn", 136, 60),
        *(("turn", t, 4) for t in range(137, 140)), ("turn", 140, 40),
        *(("motion", t, 2) for t in range(141, 197)),
        ("compare", followup, 64), ("score", 1196, 76),
    ]


def draw_scene(font_path, scene, frames, actions, cuts):
    ink, muted, background = "#f6f7f6", "#bfccd6", "#121d28"
    delta = scene["followup"]["horizontal_px"]
    captions = {
        "opening": ("SDCP makes the same first 33 decisions.",
                    "Both revisions play the same board. Holding Space turns the marker and speeds it up."),
        "detail": ("The next crossing leads left, toward the trail.",
                   "Revision 59 sees the gap shrink by 8 pixels in 0.15 seconds."),
        "turn": ("Revision 59 asks for a turn 0.20 seconds earlier.",
                 "The key state appears above each picture. The new request appears below."),
        "motion": ("Watch the dark markers move.",
                   "Both recordings run on the same clock. Each label shows the latest input request."),
        "compare": (f"The markers are {delta} pixels apart horizontally.",
                    "The rings show their positions at the same instant on each board."),
        "score": ("Best confirmed score in 60 seconds",
                  "These are the final camera images. Each score below covers the full run."),
    }

    @cache
    def face(size):
        return ImageFont.truetype(str(font_path), size)

    def label(x, y, text, size, width, color=ink, right=False):
        font = face(size)
        assert font.getlength(text) <= width, text
        draw.text((x, y), text, font=font, fill=color, anchor="rt" if right else "lt")

    def tag(x, y, name, color):
        width = round(face(25).getlength(name)) + 24
        draw.rounded_rectangle((x, y, x + width, y + 44), radius=8, fill=color)
        label(x + 12, y + 11, name, 25, width, "#ffffff")

    for part, tick, duration in cuts:
        canvas = Image.new("RGB", SIZE, background)
        draw = ImageDraw.Draw(canvas)
        label(60, 28, "SDCP     /     PRACTICE     /     NOTTURN", 25, 640, muted)
        rate = {2: "Half speed", 4: "Quarter speed"}.get(duration, "Paused")
        if part == "compare" and tick < 196:
            rate = "Replay"
        clock = "Two camera frames" if part == "detail" else f"Frame {tick}     /     {tick / FPS:.2f} s"
        label(1380, 28, f"{rate}     /     {clock}", 25, 650, muted, True)
        title, subtitle = captions[part]
        label(58, 76, title, 49, 1320)
        label(60, 145, subtitle, 29, 1320, muted)
        draw.line((60, 195, 1380, 195), "#43505d", width=2)
        for role, x, color in SIDES:
            detail = part == "detail"
            frame = 133 if detail and role == "r58" else tick
            jpeg = frames["r59" if detail else role][frame]
            heading = f"Frame {frame}    /    {frame / FPS:.2f} s" if detail else f"Revision {scene[role]['revision']}"
            label(x, 216, heading, 35, 640, ink if detail else color)
            if part == "turn":
                keys = scene[role]["decisions"][frame - frame % 4]["keys"]
                label(x + 640, 220, "Space held" if keys else "Space up", 30, 300, muted, True)
            y = 274
            with Image.open(BytesIO(jpeg)) as picture:
                assert picture.size == (640, 400)
                canvas.paste(picture, (x, y))
            if detail:
                _, crossing, top, bottom = DETAIL[frame]
                blue, amber, teal = "#36308c", "#864100", "#00655c"
                draw.rounded_rectangle((x + 231, y + crossing - 13, x + 325, y + crossing + 13),
                                       radius=7, outline=blue, width=4)
                draw.line((x + 150, y + crossing, x + 231, y + crossing), blue, 4)
                tag(x + 18, y + crossing - 22, "Crossing", blue)
                draw.rounded_rectangle((x + 149, y + top - 8, x + 263, y + bottom + 8),
                                       radius=12, outline=amber, width=4)
                draw.line((x + 263, y + bottom - 10, x + 345, y + bottom - 10), amber, 4)
                tag(x + 345, y + bottom - 32, "Trail", amber)
                cx, cy = marker(jpeg)
                draw.ellipse((x + cx - 20, y + cy - 20, x + cx + 20, y + cy + 20), outline=teal, width=4)
                draw.line((x + cx + 20, y + cy, x + 418, y + cy), teal, 4)
                tag(x + 418, y + cy - 22, "Marker", teal)
                descriptor, value = "Gap to crossing", f"{scene['gaps_px'][frame]} px"
            elif part == "compare":
                cx, cy = scene["followup"][role]
                draw.ellipse((x + cx - 24, y + cy - 24, x + cx + 24, y + cy + 24), outline="#00655c", width=5)
                descriptor, value = "From left edge", f"{cx} px"
            elif part == "score":
                points = scene[role]["best_60s"]
                descriptor, value = "Best in 60 s", "1 pt" if points == 1 else f"{points} pts"
            else:
                sent = frame - frame % 4
                tool, params = actions[role][sent]
                descriptor = f"At {sent / FPS:.2f} s"
                value = "No new press" if tool == "skip" else f"{params['key']} for {params['hold_ms']} ms"
            label(x, 727, descriptor, 32, 268, muted)
            label(x + 640, 719, value, 41, 365, ink if detail else color, True)
        yield canvas, duration


def render(benchmarks, evidence, output):
    scene, frames, actions = footage(benchmarks, evidence)
    cuts = timeline(scene["followup"]["frame"])
    font = benchmarks.parent / "site/fonts/dm-sans-bold.ttf"
    with TemporaryDirectory(dir=output.parent) as scratch:
        movie = Path(scratch) / "film.mp4"
        command = [
            "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0",
            "-c:v", "libx264", "-threads", "1", "-crf", "16", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(movie),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for canvas, duration in draw_scene(font, scene, frames, actions, cuts):
                data = canvas.tobytes()
                for _ in range(duration):
                    encoder.stdin.write(data)
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, command)
        output.hardlink_to(movie)
    return dict(sha256=sha256(output.read_bytes()).hexdigest(), bytes=output.stat().st_size,
                summary=scene["r59"]["summary"], fps=FPS, size=SIZE, seconds=sum(n for _, _, n in cuts) / FPS,
                holds_s={part + "-" + str(t): n / FPS for part, t, n in cuts if n > 4},
                games={"notturn": scene})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "evidence", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    print(json.dumps(render(args.benchmarks, args.evidence, args.output), indent=2, allow_nan=False))
