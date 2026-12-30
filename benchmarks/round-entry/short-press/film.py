"""Compare the first replies and recorded openings of two matched practice games."""
from argparse import ArgumentParser
from functools import cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


REVISIONS = {
    "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9": 50,
    "66be6df76eb2407a12caa237cf90828847c9fbac0e6c910e495ef83fdde793f0": 55,
    "6d6b24023a8444def6aeebc4dc91957673583728175b8ee0b671ab4e857c1992": 56,
}
FPS = 20
SIZE = 1440, 810
ROLES = "parent", "candidate"
# Hold the opening, show four seconds at half speed, then hold the score frame.
OPENING = [(4, 4 * FPS)] + [(tick, 2) for tick in range(5, 85)]
SCORE_HOLD = 3 * FPS


def checked(data, digest):
    assert sha256(data).hexdigest() == digest, digest
    return data


def episode(root, summary, case, role, report, score_tick):
    name = case["game"]
    folder = root / "episodes" / name
    game = summary["games"][name]
    arm = game["live"][role]
    recorded = report["recorded"]
    assert report["game"] == name and report["role"] == role
    assert report["registration"] == summary["registration"]
    assert report["notebook"] == recorded["notebook"] == summary["players"][role]
    assert report["seed"] == case["seed"] == game["seed"]
    assert report["seconds"] == case["seconds"] == game["seconds"] == 60
    assert report["replay"]["matching"] == recorded["steps"] == 299
    score = recorded["scores"]["60"]["points"]
    assert score == arm["points"]["60"]

    archive = checked((folder / f"{role}.tar.xz").read_bytes(), report["archive"]["sha256"])
    with tarfile.open(fileobj=BytesIO(archive), mode="r|xz") as stream:
        files = {item.name: stream.extractfile(item).read() for item in stream if item.isfile()}

    def evidence(filename):
        return checked(files[f"{role}/{filename}"], recorded["evidence"][filename])

    request = json.loads(evidence("camera-requests.jsonl").splitlines()[0])
    turns = evidence("turns.jsonl").splitlines()
    first = json.loads(turns[0])
    receipt = json.loads(turns[1])["previous"]
    pictures = json.loads(evidence("pictures.json"))
    assert first["frame"] == request["frame"] == pictures[0]["frame"] == 4
    assert first["fps"] == FPS and first["seconds"] == 4 / FPS
    assert request["fields"]["info"]["controls"] == case["registry"]["controls"]
    assert receipt["tool"] == first["tool"] and receipt["ok"]
    assert first["tool"] in ("skip", "press_key")
    recent = [pair for row in pictures for pair in row["recent"]]
    assert len(recent) == 1196 and all(t == i / FPS for i, (t, _) in enumerate(recent, 1))
    assert recent[3][1] == pictures[0]["image"] == first["image_sha256"]
    frames = {}
    for tick, _ in OPENING + [(score_tick, SCORE_HOLD)]:
        key = recent[tick - 1][1]
        frames[tick] = checked(files[f"pictures/{key}.jpg"], key)
    assert 84 < score_tick <= len(recent)
    assert recorded["scores"]["60"]["frame"] <= score_tick
    return {
        "score_frame": recorded["scores"]["60"]["frame"],
        "shown_frame": score_tick,
        "shown_sha256": recent[score_tick - 1][1],
        "revision": REVISIONS[report["notebook"]],
        "report": arm["report"],
        "first_reply": {"tool": first["tool"], "params": first["params"]},
        "best_60s": score,
    }, frames


def scene(fonts, name, instruction, players, frames, pipe):
    background = "#121d28"
    canvas = Image.new("RGB", SIZE, background)
    draw = ImageDraw.Draw(canvas)
    ink, muted, accent = "#f6f7f6", "#bfccd6", "#91e0cc"

    @cache
    def typeface(size, bold):
        path = fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")
        return ImageFont.truetype(str(path), size)

    def label(x, y, text, size, color=ink, right=False, bold=True, width=640):
        font = typeface(size, bold)
        assert font.getlength(text) <= width, text
        draw.text((x, y), text, font=font, fill=color, anchor="rt" if right else "lt")

    label(60, 38, f"SDCP     /     PRACTICE     /     {name.upper()}", 25, muted)
    label(57, 91, f"“{instruction}”", 56, width=1320)
    draw.line((60, 176, 1380, 176), "#43505d", width=2)
    for x, player in zip((60, 740), players):
        label(x, 206, f"Revision {player['revision']}", 36)
        reply = player["first_reply"]
        params = reply["params"]
        action = "Skip"
        if reply["tool"] == "press_key":
            action = f"Press {params['key']} for {params['hold_ms']} ms"
        label(x, 722, "First reply", 32, muted, bold=False)
        label(x + 640, 718, action, 38, accent, right=True, width=460)

    score_tick = players[1]["shown_frame"]
    for tick, duration in OPENING + [(score_tick, SCORE_HOLD)]:
        if tick == 4:
            caption = "First request     /     Frame 4"
        elif tick == score_tick:
            caption = "Score recorded"
        else:
            caption = "Half speed     /     Game time"
        draw.rectangle((740, 26, 1390, 76), fill=background)
        label(1225, 38, caption, 25, muted, right=True)
        label(1380, 38, f"{tick / FPS:.2f} s", 25, right=True)
        for x, player, reel in zip((60, 740), players, frames):
            with Image.open(BytesIO(reel[tick])) as image:
                assert image.size == (640, 400)
                canvas.paste(image, (x, 266))
            if tick == score_tick:
                draw.rectangle((x, 680, x + 640, 790), fill=background)
                label(x, 722, "Best in 60 s", 32, muted, bold=False)
                score = player["best_60s"]
                points = "1 pt" if score == 1 else f"{score} pts"
                label(x + 640, 714, points, 44, accent, right=True)
        data = canvas.tobytes()
        for _ in range(duration):
            pipe.write(data)


def render(bench, root, output):
    outcome = json.loads((root / "outcome.json").read_bytes())
    summary = json.loads(checked((root / "summary.json").read_bytes(), outcome["summary"]))
    registration = json.loads(checked((root / "registration.json").read_bytes(), summary["registration"]))
    assert registration["players"] == summary["players"]
    games = {}
    with TemporaryDirectory(dir=output.parent) as scratch:
        movie = Path(scratch) / "film.mp4"
        command = [
            "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(movie),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for name in ("rwheel", "notturn"):
                case = registration["games"][name]
                assert case["game"] == name
                controls = case["registry"]["controls"].removeprefix("Space is the only button. ")
                instruction = controls[:controls.index(".") + 1]
                reports = {}
                for role in ROLES:
                    card = root / "episodes" / name / f"{role}.json"
                    digest = summary["games"][name]["live"][role]["report"]
                    reports[role] = json.loads(checked(card.read_bytes(), digest))
                last_peak = max(r["recorded"]["scores"]["60"]["frame"] for r in reports.values())
                score_tick = max(85, last_peak)
                players, frames = zip(*(episode(root, summary, case, role, reports[role], score_tick)
                                        for role in ROLES))
                assert frames[0][4] == frames[1][4]
                games[name] = {"instruction": instruction, "seed": case["seed"], **dict(zip(ROLES, players))}
                scene(bench.parent / "site/fonts", name, instruction, players, frames, encoder.stdin)
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, command)
        output.hardlink_to(movie)
    return {
        "sha256": sha256(output.read_bytes()).hexdigest(), "bytes": output.stat().st_size,
        "summary": outcome["summary"], "fps": FPS, "size": SIZE,
        "seconds": len(games) * (sum(duration for _, duration in OPENING) + SCORE_HOLD) / FPS,
        "opening": {"first_frame": 4, "last_frame": 84, "rate": 0.5, "first_hold_s": 4, "score_hold_s": 3},
        "games": games,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "study", "output"):
        cli.add_argument(name, type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    print(json.dumps(render(args.benchmarks, args.study, args.output), indent=2))
