"""Film one verified four-camera comparison for each of six independently written games."""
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
from tempfile import NamedTemporaryFile

from PIL import Image, ImageDraw, ImageFont


SIZE = 1856, 1200
FPS = 20
INK, MATTE, RULE = "#0d192a", "#1b3047", "#395169"
WHITE, MUTED = "#f6f9ff", "#b8c8db"
GOLD, SKY, LIME = "#ffcf76", "#96ceff", "#c1f780"
BOOKS = {
    "ranked": "34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa",
    "reference": "d8a79e7a25745a919d74ac05962f235624fe8a9e3909efd2b226713c3fbc1649",
    "trial": "2a314a4b18427c76ea9c05a2ef5f4d34b7dc44531649adc6d032b6630bbbf0b6",
}
PANELS = {
    "proof": (42, 226, "Scripted check", GOLD),
    "ranked": (946, 226, "#389   Ranked player", SKY),
    "reference": (42, 708, "#397   Previous player", WHITE),
    "trial": (946, 708, "#398   New player", LIME),
}
GOALS = {
    "runner": ("Jump over the cargo crates.", "Crates cleared"),
    "drag": ("Drag the red ball onto the blue square and release it.", "Completed drops"),
    "aim": ("Shoot the moving red buoys. Avoid the green ones.", "Red targets hit"),
    "columns": ("Drop a gold disc into a column. Try to line up four.", "Gold discs placed"),
    "discs": ("Place a black disc to trap and flip white discs.", "Capture moves"),
    "field": ("Uncover safe squares without hitting a mine.", "Safe squares"),
}


def fonts(benchmarks):
    folder = benchmarks.parent / "site/fonts"
    files = {
        "dm-sans": "b0ae3e89a7d3ef2b1838bb4b1ceb0b17cc3435af061eee809d76aa623ff116e9",
        "dm-sans-bold": "2a8e7f713ee79fbccdef3cef5c787aff47580299f7da60144961e7db2ec08211",
        "barlow-semibold": "cb75439ae401f77624d5b268ea25fd7556e34803fccbd2f92e937a4f3856a1da",
    }
    for name, pin in files.items():
        assert sha256((folder / f"{name}.ttf").read_bytes()).hexdigest() == pin

    def face(size, family="dm-sans-bold"):
        return ImageFont.truetype(str(folder / f"{family}.ttf"), size)

    return dict(title=face(58), body=face(33, "dm-sans"), name=face(34), data=face(30),
                detail=face(26, "dm-sans"), label=face(26, "barlow-semibold"), clock=face(48))


def caption(frame, faces, x, y, content, style, color=WHITE, width=1772, *, right=False):
    font = faces[style]
    if font.getlength(content) > width:
        raise ValueError(f"Caption too long for {width} pixels: {content}")
    ImageDraw.Draw(frame).text((x, y), content, fill=color, font=font, anchor="rs" if right else "ls")


def page(faces, heading, detail):
    frame = Image.new("RGB", SIZE, INK)
    caption(frame, faces, 42, 44, "SDCP    /    LOCAL PRACTICE", "label", LIME)
    caption(frame, faces, 40, 109, heading, "title")
    caption(frame, faces, 42, 155, detail, "body", MUTED)
    return frame


@lru_cache(maxsize=18)
def picture(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != path.stem:
        raise ValueError(f"Changed camera picture {path.name}")
    with Image.open(BytesIO(raw)) as image:
        assert image.size == (640, 400)
        return image.convert("RGB")


def describe(row):
    tool, p = row["tool"], row["params"]
    if tool == "click":
        return f"Click {p['x']}, {p['y']}"
    if tool == "drag":
        return f"Drag to {p['x2']}, {p['y2']}"
    if tool == "press_key":
        return p["key"]
    if tool == "hold_keys":
        return "Hold " + " + ".join(p["keys"])
    if tool == "sequence":
        keys = [key for step in p["steps"] for key in step.get("keys", [])]
        if len(keys) == 1:
            return keys[0] + " pulse"
    return tool.replace("_", " ").capitalize()


class Track:
    """Keep the submitted commands and photographed effects on separate game clocks."""

    def __init__(self, folder, card):
        self.card = card
        for name, pin in card["evidence"].items():
            assert sha256((folder / name).read_bytes()).hexdigest() == pin
        self.frames = {}
        for packet in json.loads((folder / "pictures.json").read_bytes()):
            for seconds, key in packet["recent"]:
                tick = len(self.frames) + 1
                assert seconds == tick / FPS
                self.frames[tick] = folder / "pictures" / (key + ".jpg")
        rows = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
        assert len(rows) == card["steps"] and 4 * len(rows) == card["pictures"] == len(self.frames)
        self.inputs = {r["frame"]: describe(r) for r in rows if r["tool"] != "skip"}
        self.ticks = list(self.inputs)
        self.points = [event["frame"] for event in card["events"]]
        assert len(self.ticks) == card["active"] and len(self.points) == card["score"]


def opening(faces, cases, proofs):
    frame = page(faces, "Can SDCP play six new games?",
                 "I froze three versions before the games were written. Each got 30 seconds per game.")
    caption(frame, faces, 1814, 44, "SCRIPTED CHECKS    /    FIRST POINT", "label", GOLD, right=True)
    for i, (name, track) in enumerate(proofs.items()):
        x, y = 44 + 604 * (i % 3), 210 + 450 * (i // 3)
        tick = track.points[0]
        photo = picture(track.frames[tick])
        frame.paste(photo.resize((560, 350), Image.Resampling.LANCZOS), (x, y))
        caption(frame, faces, x, y + 398, cases[name]["registry"]["title"], "name", width=365)
        caption(frame, faces, x + 560, y + 398, f"{tick / FPS:g} s", "name", GOLD, 195, right=True)
    caption(frame, faces, 42, 1150,
            "A separate script showed how to score in each game. The players had to find their own moves.", "body")
    return frame


def panel(frame, faces, role, track, tick):
    x, y, title, accent = PANELS[role]
    shown = min(tick, len(track.frames))
    count = bisect_right(track.ticks, shown)
    score = bisect_right(track.points, shown)
    if tick > shown:
        assert role == "proof"
        title += f"  ·  held at {shown / FPS:g} s"
    caption(frame, faces, x, y - 16, title, "name", accent, 505)
    inputs = "input" if count == 1 else "inputs"
    points = "point" if score == 1 else "points"
    caption(frame, faces, x + 868, y - 16, f"{count} {inputs}    /    {score} {points}",
            "data", WHITE, 350, right=True)
    frame.paste(picture(track.frames[shown]), (x, y))
    ImageDraw.Draw(frame).rectangle((x + 640, y, x + 867, y + 399), fill=MATTE)
    left = x + 657
    caption(frame, faces, left, y + 44, "LAST INPUT", "label", MUTED)
    if count:
        latest = track.ticks[count - 1]
        caption(frame, faces, left, y + 85, track.inputs[latest], "detail", WHITE, 198)
        caption(frame, faces, left, y + 121, f"at {latest / FPS:g} s", "detail", MUTED)
    else:
        caption(frame, faces, left, y + 85, "None", "data", WHITE)
    for offset, label, field in ((190, "STARTED", "entry_frame"), (308, "FIRST POINT", "first_point_frame")):
        stamp = track.card[field]
        seen = stamp is not None and stamp <= shown
        caption(frame, faces, left, y + offset, label, "label", MUTED)
        caption(frame, faces, left, y + offset + 44, f"{stamp / FPS:g} s" if seen else "—",
                "name", accent if seen else MUTED)


def clip(faces, case, tracks):
    players = [tracks[role].card for role in BOOKS]
    assert all((p["steps"], p["pictures"], p["receipts"]) == (149, 596, 148) for p in players)
    base = page(faces, case["registry"]["title"], GOALS[case["game"]][0])
    # Show every frame through the scripted entry and point before condensing the rest.
    proof = tracks["proof"]
    opening_end = max(52, proof.points[0] + 6)
    assert proof.card["entry_frame"] < proof.points[0] <= opening_end <= len(proof.frames)
    stalled = all(p["active"] <= 1 and p["score"] == 0 for p in players)
    speed = 12 if stalled else 5
    guide = "The left light confirms a start. The middle lights count points."
    result = guide
    if all(p["active"] == 0 for p in players):
        result = "All three players waited for all 149 turns."
    elif stalled:
        starters = [PANELS[role][2].split()[0] for role in BOOKS if tracks[role].card["entry_frame"]]
        if len(starters) == 3:
            result = "All three players started. None sent another input."
        elif starters:
            result = f"Only {' and '.join(starters)} started. No player earned a point."
    elif all(not p["score"] for p in players):
        result = "None of the three players earned a point."
    ticks = list(range(4, opening_end + 1)) + list(range(opening_end + speed, 596, speed)) + [596]
    for tick in ticks:
        frame = base.copy()
        mode = "OPENING AT 1×" if tick <= opening_end else f"CONDENSED REPLAY AT {speed}×"
        caption(frame, faces, 1814, 44, mode, "label", MUTED, right=True)
        caption(frame, faces, 1814, 116, f"{tick / FPS:.2f} s   /   30 s", "clock", right=True)
        for role, track in tracks.items():
            panel(frame, faces, role, track, tick)
        draw = ImageDraw.Draw(frame)
        draw.rectangle((42, 1132, 1814, 1137), RULE)
        draw.rectangle((42, 1132, 42 + round(1772 * tick / 600), 1137), LIME)
        note = guide if tick <= opening_end else result
        caption(frame, faces, 42, 1180, note, "detail", MUTED)
        yield frame, 32 if tick == 596 else 1


def value(card):
    if card["score"]:
        return str(card["score"])
    if not card["active"]:
        return "0 · idle"
    return "0 · started" if card["entry_frame"] else "0 · no start"


def summary(faces, cases, controls, report):
    scored = len(report["progress"]["trial"])
    title = f"#398 scored in {scored} of 6 new games"
    if not any(report["progress"].values()):
        title = "All three players scored zero in every game"
    frame = page(faces, title,
                 "A point needs a visible result after an input. Each game counts up to eight points.")
    caption(frame, faces, 1814, 44, "FINAL SCORES    /    30 SECONDS PER PLAYER", "label", MUTED, right=True)
    draw = ImageDraw.Draw(frame)
    cells = {"proof": (951, "CHECK"), "ranked": (1236, "#389"),
             "reference": (1521, "#397"), "trial": (1806, "#398")}
    caption(frame, faces, 42, 238, "GAME", "label", MUTED)
    caption(frame, faces, 408, 238, "WHAT COUNTS", "label", MUTED)
    for role, (x, label) in cells.items():
        caption(frame, faces, x, 238, label, "data", PANELS[role][3], right=True)
    for i, (name, game) in enumerate(report["games"].items()):
        y = 308 + i * 78
        draw.line((42, y - 52, 1814, y - 52), RULE, 2)
        caption(frame, faces, 42, y, cases[name]["registry"]["title"], "name", width=355)
        caption(frame, faces, 408, y, GOALS[name][1], "body", MUTED, 385)
        cards = dict(proof=controls[name], **game["players"])
        for role, (x, _) in cells.items():
            caption(frame, faces, x, y, value(cards[role]), "name", PANELS[role][3], 274, right=True)
    draw.rectangle((42, 745, 1814, 920), MATTE)
    for y, label, field in ((813, "Games started", "entry_frame"), (887, "Games with points", "score")):
        caption(frame, faces, 65, y, label, "name")
        for role, (x, _) in cells.items():
            cards = controls.values() if role == "proof" else [g["players"][role] for g in report["games"].values()]
            total = sum(bool(c[field]) for c in cards)
            caption(frame, faces, x, y, f"{total} / 6", "name", PANELS[role][3], 250, right=True)
    for y, role, number, totals in ((1004, "reference", 397, report["outcomes"]),
                                   (1070, "ranked", 389, report["vs_ranked"])):
        caption(frame, faces, 42, y, f"#398 vs #{number}", "name")
        line = f"{totals['trial']} higher      /      {totals['tie']} tied      /      {totals[role]} lower"
        caption(frame, faces, 408, y, line, "name", LIME)
    caption(frame, faces, 42, 1150, "Idle means the player sent no input during the entire round.", "body", MUTED)
    return frame


def scenes(lab, faces, plan, controls, results):
    cases = plan["cases"]
    assert tuple(cases) == tuple(results["games"]) == tuple(GOALS)
    proofs = {name: Track(lab / "pairs" / f"{name}-proof", controls[name]) for name in cases}
    yield opening(faces, cases, proofs), 120
    for name, case in cases.items():
        tracks = {"proof": proofs[name]}
        for role, card in results["games"][name]["players"].items():
            tracks[role] = Track(lab / "pairs" / f"{name}-{role}", card)
        yield from clip(faces, case, tracks)
    yield summary(faces, cases, controls, results), 190


def render(lab, benchmarks, kit, output, registration):
    judge = run_path(str(lab / "grade.py"))
    read, digest = judge["read"], judge["digest"]
    results = judge["compare"](lab, benchmarks, kit, registration)
    assert results == read(lab / "results.json")
    plan = read(lab / "registration.json")
    assert plan["books"] == BOOKS and plan["fps"] == FPS
    controls = read(lab / "controls.json")["observations"]
    faces = fonts(benchmarks)
    count = 0
    with NamedTemporaryFile(dir=output.parent, prefix=output.stem + ".", suffix=".mp4") as temp:
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", temp.name]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as stream:
                for frame, repeat in scenes(lab, faces, plan, controls, results):
                    raw = frame.tobytes()
                    for _ in range(repeat):
                        stream.write(raw)
                    count += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(temp.name)
    return dict(size=SIZE, frames=count, fps=FPS, seconds=count / FPS, bytes=output.stat().st_size,
                sha256=digest(output), registration=registration, controls=plan["controls"],
                results=digest(lab / "results.json"))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("--registration", required=True)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode) or options.output.exists():
        cli.error("Use python -I -B with assertions and a fresh output path")
    print(json.dumps(render(**vars(options)), indent=2))
