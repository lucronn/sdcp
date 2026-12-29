"""Three synchronized runs from the registered camera archive."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import NamedTemporaryFile

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "independent/film.py"
assert sha256(SOURCE.read_bytes()).hexdigest() == "949755be86dc01cb74731ffb45ea7287a512542e352baeb39332e7cc1dabfcb4"
film = run_path(str(SOURCE))
FPS = film["FPS"]
SIZE = 1920, 1080
caption, picture = film["caption"], film["picture"]
WHITE, MUTED, INK, MATTE, RULE = (film[key] for key in ("WHITE", "MUTED", "INK", "MATTE", "RULE"))
LIME, GOLD, SKY = film["LIME"], film["GOLD"], film["SKY"]
LABELS = {"ranked": ("#389   Kaggle entry", SKY), "reference": ("Revision 16", WHITE),
          "trial": ("Revision 17", LIME)}
GOALS = {"runner": "Jump over obstacles", "drag": "Complete a drop", "aim": "Hit a moving target",
         "columns": "Place a disc", "discs": "Capture opposing discs", "field": "Reveal a safe square"}


def page(faces, series, title, detail):
    frame = Image.new("RGB", SIZE, INK)
    caption(frame, faces, 40, 62, "SDCP    /    LOCAL PRACTICE", "label", LIME)
    label = "DEVELOPMENT REMATCH" if series == "rematch" else "NEW INDEPENDENT GAMES"
    caption(frame, faces, 1880, 62, label, "label", MUTED, right=True)
    caption(frame, faces, 38, 142, title, "title", width=1440)
    caption(frame, faces, 40, 197, detail, "body", MUTED)
    return frame


def panel(frame, faces, role, track, x, tick):
    label, accent = LABELS[role]
    count = bisect_right(track.ticks, tick)
    score = bisect_right(track.points, tick)
    caption(frame, faces, x, 279, label, "name", accent)
    caption(frame, faces, x + 595, 279, f"{score} / 8", "name", right=True)
    image = picture(track.frames[tick])
    frame.paste(image.resize((595, 372), Image.Resampling.LANCZOS), (x, 310))
    draw = ImageDraw.Draw(frame)
    for index in range(8):
        left = x + index * 75
        draw.rectangle((left, 699, left + 69, 707), accent if index < score else MATTE)
    last = "No input"
    if count:
        stamp = track.ticks[count - 1]
        last = f"{track.inputs[stamp]}   at {stamp / FPS:g} s"
    def when(event):
        return f"{event / FPS:g} s" if event and event <= tick else "—"

    second = track.points[1] if len(track.points) > 1 else None
    start = track.card["entry_frame"]
    move = next((frame for frame in track.ticks if start and frame >= start), None)
    rows = [("LAST INPUT", last), ("STARTED", when(start)), ("NEXT INPUT", when(move)),
            ("FIRST POINT", when(track.card["first_point_frame"])), ("SECOND POINT", when(second))]
    for i, (name, value) in enumerate(rows):
        y = 756 + 43 * i
        caption(frame, faces, x, y, name, "label", MUTED)
        caption(frame, faces, x + 595, y, value, "data", WHITE, 423, right=True)


def clips(faces, series, lab, plan, report):
    games = report["games"]
    for name, result in games.items():
        case = plan["cases"][name]
        tracks = {role: film["Track"](lab / "pairs" / f"{name}-{role}", card)
                  for role, card in result["players"].items()}
        assert all(len(track.frames) == 596 and track.card["steps"] == 149 for track in tracks.values())
        base = page(faces, series, case["registry"]["title"], GOALS[name] + ". Each player gets 30 seconds.")
        for tick in [*range(1, 61), *range(64, 597, 4)]:
            frame = base.copy()
            speed = 1 if tick <= 60 else 4
            caption(frame, faces, 1880, 142, f"{tick / FPS:.2f} s    /    {speed}×", "clock", right=True)
            for i, role in enumerate(LABELS):
                panel(frame, faces, role, tracks[role], 40 + 622 * i, tick)
            draw = ImageDraw.Draw(frame)
            draw.rectangle((40, 963, 1880, 968), RULE)
            draw.rectangle((40, 963, 40 + round(1840 * tick / 600), 968), LIME)
            caption(frame, faces, 40, 1020, "Scores count visible outcomes after an input, up to eight per game.", "body", MUTED)
            yield frame, 30 if tick in (4, 596) else 1

    totals = report["progress"]
    heading = f"Revision 17 scored in {len(totals['trial'])} of {len(games)} games"
    twice = sum(result["players"]["trial"]["score"] >= 2 for result in games.values())
    detail = f"Second point in {twice} of {len(games)} games. Idle means the player skipped all 149 turns."
    summary = page(faces, series, heading, detail)
    for i, (title, color) in enumerate(LABELS.values()):
        caption(summary, faces, 990 + 440 * i, 303, title, "name", color, 430, right=True)
    for row, (name, result) in enumerate(games.items()):
        y = 397 + row * 83
        ImageDraw.Draw(summary).line((40, y - 58, 1880, y - 58), RULE, 2)
        caption(summary, faces, 40, y, plan["cases"][name]["registry"]["title"], "name", width=530)
        for i, (role, (_, color)) in enumerate(LABELS.items()):
            card = result["players"][role]
            value = str(card["score"]) if card["active"] else "Idle"
            caption(summary, faces, 990 + 440 * i, y, value, "name", color, right=True)
    for i, (role, tally) in enumerate((("ranked", report["vs_ranked"]), ("reference", report["outcomes"]))):
        opponent = "#389" if role == "ranked" else LABELS[role][0]
        line = f"Against {opponent}        {tally['trial']} higher          {tally['tie']} tied          {tally[role]} lower"
        caption(summary, faces, 40, 940 + i * 68, line, "name", LIME)
    yield summary, 155


def render(lab, benchmarks, kit, output, series, registration):
    judge = run_path(str(lab / "grade.py"))
    read, digest = judge["read"], judge["digest"]
    results = judge["compare"](lab, benchmarks, kit, registration)
    assert results == read(lab / "results.json")
    plan = read(lab / "registration.json")
    assert plan["books"] == dict(film["BOOKS"], reference="ef217311c9bbbb7131fa062286dabe2ad1b297cd6129e04d9764894b3936a6d7",
                                  trial="411b06a03357012cfc0bfc54b85dbfbbeeee7e7cdac664c1ac82b2554ef5fbad")
    assert plan["fps"] == FPS
    assert set(results["games"]) == GOALS.keys()
    if series == "rematch":
        original = benchmarks / "round-entry/contrast/fresh/results.json"
        assert digest(original) == "3f92a1cbf88e2e7814c08f893a2cd7007bfbd84c3ce27c55d54ccd65a90a254d"
        prior = read(original)["games"]
        for name, game in results["games"].items():
            assert game["players"]["ranked"] == prior[name]["players"]["ranked"]
            assert game["players"]["reference"] == prior[name]["players"]["trial"]
    faces = film["fonts"](benchmarks)
    count = 0
    with NamedTemporaryFile(dir=output.parent, prefix=output.stem + ".", suffix=".mp4") as temp:
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-filter_threads", "1",
               "-threads", "1", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", temp.name]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as stream:
                for frame, repeat in clips(faces, series, lab, plan, results):
                    raw = frame.tobytes()
                    for _ in range(repeat):
                        stream.write(raw)
                    count += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(temp.name)
    return dict(series=series, size=SIZE, frames=count, fps=FPS, seconds=count / FPS,
                bytes=output.stat().st_size, sha256=digest(output), registration=registration,
                controls=plan["controls"], results=digest(lab / "results.json"))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("--series", choices=("rematch", "new"), required=True)
    cli.add_argument("--registration", required=True)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode) or options.output.exists():
        cli.error("Use python -I -B with assertions and a fresh output path")
    print(json.dumps(render(**vars(options)), indent=2))
