"""Show the shared opening, return of the controls and first different NOTTURN reply."""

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

from PIL import Image, ImageDraw, ImageFont


READER = "05d52e7123999d5d93c8f6c5ff384f307e6c5bc876a27c1774a186fd9c34e6cf"
SOURCE = "622a64aade100e69bfcc2e17a3cfc8220c21a52112762709bbc5e03d16690e72"
CANDIDATE = "1cfd98e53d1e3a76611ef86494edd12f8a7b70b3a826cbf59e2c79ab28585a47"
# SHA-256 of the 956 consecutive binary JPEG digests from the original six-point run.
PREFIX = "a814a83e6ff0eaa217f2e85ccdfffb88cc1667323d0186e90e166bb8693ad730"
FPS, SIZE = 20, (1440, 810)
SIDES = (("parent", 60, "#ffcf91"), ("candidate", 740, "#91e0cc"))


def resources():
    script = Path(__file__).resolve()
    progress = script.parents[3]
    if script.parents[2].name != "benchmarks":
        progress = progress.with_name("sdcp-progress")
    path = progress / "benchmarks/round-entry/short-press/film.py"
    assert sha256(path.read_bytes()).hexdigest() == READER
    spec = spec_from_file_location("short_press", path)
    reader = module_from_spec(spec)
    spec.loader.exec_module(reader)
    reader.REVISIONS[CANDIDATE] = 58
    return reader, progress / "site/fonts/dm-sans-bold.ttf"


def timeline():
    # Durations are output frames. Keep both cameras on the same SDK clock across cuts.
    return [
        (4, 26), *((t, 2) for t in range(5, 12)),
        (12, 30), *((t, 2) for t in range(13, 33)),
        *((t, 1) for t in range(584, 620)), (620, 24),
        *((t, 1) for t in range(920, 952)),
        (952, 22), *((t, 2) for t in range(953, 956)),
        (956, 40), *((t, 2) for t in range(957, 997)),
        (1196, 50),
    ]


def replies(reader, folder, role, report):
    card = report["recorded"]
    with tarfile.open(folder / f"{role}.tar.xz", "r:xz") as archive:
        def evidence(name):
            data = archive.extractfile(f"{role}/{name}").read()
            return reader.checked(data, card["evidence"][name])

        pictures = json.loads(evidence("pictures.json"))
        turns = list(map(json.loads, evidence("turns.jsonl").splitlines()))
    images = [key for row in pictures for _, key in row["recent"]]
    assert sha256(bytes.fromhex("".join(images[:956]))).hexdigest() == PREFIX
    assert len(turns) == 299 and card["receipts"] == 298
    actions = {}
    for i, turn in enumerate(turns):
        frame = turn["frame"]
        assert frame == (i + 1) * 4 and turn["image_sha256"] == images[frame - 1]
        if i:
            receipt = turn["previous"]
            assert receipt["ok"] and receipt["tool"] == turns[i - 1]["tool"]
        actions[frame] = dict(tool=turn["tool"], params=turn["params"])
    return actions


def footage(reader, evidence, cuts):
    root = evidence / "recovery"
    raw = (root / "summary.json").read_bytes()
    summary = json.loads(raw)
    plan = json.loads(reader.checked((root / "registration.json").read_bytes(), summary["registration"]))
    freeze = json.loads(reader.checked((evidence / "freeze.json").read_bytes(), plan["freeze"]))
    assert freeze["source"] == SOURCE and plan["freeze"] == summary["freeze"]
    assert freeze["players"] == plan["players"] == summary["players"]
    assert reader.REVISIONS[plan["players"]["parent"]] == 50
    assert plan["players"]["candidate"] == CANDIDATE
    case = plan["games"]["notturn"]
    assert case["game"] == "notturn" and case["seed"] == 847499957
    game = summary["games"]["notturn"]
    comparison = game["comparison"]
    assert comparison["first_difference"] == comparison["first_exact_difference"] == 956
    assert 956 < comparison["first_different_picture"] <= 996
    folder = root / "episodes/notturn"
    reader.OPENING = cuts[:-1]
    frames, actions = {}, {}
    scene = dict(seed=case["seed"], instruction=case["registry"]["controls"].splitlines()[0],
                 matching_replies=238, title_frame=922, controls_frame=952, first_difference=956,
                 first_different_picture=comparison["first_different_picture"], prefix_sha256=PREFIX)
    for role in reader.ROLES:
        arm = game["live"][role]
        report = json.loads(reader.checked((folder / f"{role}.json").read_bytes(), arm["report"]))
        assert report["archive"] == arm["archive"]
        player, frames[role] = reader.episode(root, summary, case, role, report, cuts[-1][0])
        actions[role] = replies(reader, folder, role, report)
        records = report["recorded"]["scores"]["60"]["records"]
        assert any(row["frame"] == 613 and row["points"] == 6 for row in records)
        player.update(records=records, turn_reply=actions[role][12], focus_reply=actions[role][956],
                      focus_sha256=sha256(frames[role][956]).hexdigest())
        scene[role] = player
    parent, candidate = actions["parent"], actions["candidate"]
    assert all(parent[t] == candidate[t] for t in range(4, 956, 4))
    tap = dict(tool="press_key", params=dict(key="Space", hold_ms=100))
    skip = dict(tool="skip", params={})
    assert parent[4] == candidate[956] == tap
    assert parent[12] == dict(tool="press_key", params=dict(key="Space", hold_ms=400))
    assert parent[952] == parent[956] == skip
    assert all(parent[t] == skip for t in range(960, 1197, 4))
    assert frames["parent"][956] == frames["parent"][996] != frames["candidate"][996]
    return sha256(raw).hexdigest(), scene, frames


def caption(tick):
    if tick <= 32:
        return "Both players tap to start and hold to turn."
    if tick <= 620:
        return "Both players score six points in the first round."
    if tick <= 955:
        return "The title returns, then the steering instructions."
    if tick <= 996:
        return "After 238 matching replies, only revision 58 taps again."
    return "Best score across the full minute"


def readout(player, tick):
    if tick <= 32:
        if tick < 12:
            return "Start at 0.20 s", "Space for 100 ms"
        return "Turn at 0.60 s", "Space for 400 ms"
    if tick <= 620:
        score = max(row["points"] for row in player["records"] if row["frame"] <= tick)
        return "Best so far", str(score)
    if tick < 956:
        return "Matching replies", str(tick // 4)
    if tick <= 996:
        return "At 47.80 s", "Skip" if player["focus_reply"]["tool"] == "skip" else "Space for 100 ms"
    return "Best in 60 s", f"{player['best_60s']} pts"


def draw_scene(font_path, scene, frames, cuts, pipe):
    background, ink, muted = "#121d28", "#f6f7f6", "#bfccd6"
    canvas = Image.new("RGB", SIZE, background)
    draw = ImageDraw.Draw(canvas)

    @cache
    def typeface(size):
        return ImageFont.truetype(str(font_path), size)

    def label(x, y, text, size, width, color=ink, right=False):
        font = typeface(size)
        assert font.getlength(text) <= width, text
        draw.text((x, y), text, font=font, fill=color, anchor="rt" if right else "lt")

    label(60, 30, "SDCP     /     PRACTICE     /     NOTTURN", 26, 640, muted)
    instruction = scene["instruction"].removeprefix("Space is the only button. ")
    label(60, 145, f"“{instruction}”", 30, 1320, muted)
    draw.line((60, 201, 1380, 201), "#43505d", width=2)
    for role, x, color in SIDES:
        label(x, 222, f"Revision {scene[role]['revision']}", 36, 640, color)

    for tick, duration in cuts:
        draw.rectangle((60, 70, 1380, 140), fill=background)
        label(57, 78, caption(tick), 47, 1320)
        draw.rectangle((720, 20, 1390, 66), fill=background)
        rate = {1: "Real time", 2: "Half speed"}.get(duration, "Paused")
        label(990, 30, rate, 26, 255, muted, right=True)
        label(1020, 30, "/", 26, 25, muted)
        label(1210, 30, f"Frame {tick}", 26, 165, muted, right=True)
        label(1240, 30, "/", 26, 25, muted)
        label(1380, 30, f"{tick / FPS:.2f} s", 26, 115, muted, right=True)
        for role, x, color in SIDES:
            with Image.open(BytesIO(frames[role][tick])) as image:
                assert image.size == (640, 400)
                canvas.paste(image, (x, 278))
            draw.rectangle((x, 695, x + 640, 790), fill=background)
            left, right = readout(scene[role], tick)
            label(x, 727, left, 32, 270, muted)
            label(x + 640, 721, right, 41, 360, color, right=True)
        data = canvas.tobytes()
        for _ in range(duration):
            pipe.write(data)


def render(evidence, output):
    reader, font = resources()
    cuts = timeline()
    pin, scene, frames = footage(reader, evidence, cuts)
    with TemporaryDirectory(dir=output.parent) as scratch:
        movie = Path(scratch) / "film.mp4"
        command = [
            "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0",
            "-c:v", "libx264", "-threads", "1", "-crf", "16", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(movie),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            draw_scene(font, scene, frames, cuts, encoder.stdin)
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, command)
        output.hardlink_to(movie)
    return dict(sha256=sha256(output.read_bytes()).hexdigest(), bytes=output.stat().st_size,
                summary=pin, fps=FPS, size=SIZE, seconds=sum(n for _, n in cuts) / FPS,
                holds_s={t: n / FPS for t, n in cuts if n > 2}, games={"notturn": scene})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("output", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    print(json.dumps(render(args.evidence, args.output), indent=2, allow_nan=False))
