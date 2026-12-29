"""Show the two matched cameras, the wording, requested gestures and photographed outcomes."""
from argparse import ArgumentParser
import json
from math import hypot
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import ImageDraw


judge = run_path(str(Path(__file__).with_name("compare.py")))
driver, digest = judge["driver"], judge["digest"]
TITLES = {"drag": "What should move?", "aim": "Which targets are off limits?"}
FPS, SIZE = 20, (1120, 854)


def streams(lab, case, pair, name, camera, prior):
    assert case["viewport"] == [640, 400] and case["seconds"] == 30
    assert pair["parent"]["first"] == pair["trial"]["first"]
    shots = {}
    for role, card in pair.items():
        folder = lab / "pairs" / f"{name}-{role}"
        frames, turns = camera["recording"](folder, case, card, prior)
        first = next((turn for turn in turns if turn["frame"] == card["first_move"]), None)
        shots[role] = (frames, first)
    return shots


def introduction(plan, recordings, style, faces, camera):
    page, _, text = style["page"](faces, "What do “it” and “ones” refer to?")
    text(36, 170, "Both versions of SDCP got the same instructions and 30 seconds per game.", "body")
    for x, (name, pair) in zip((36, 580), recordings.items(), strict=True):
        frames, first = pair["trial"]
        tick = first["frame"] if first else 4
        photo, _, _ = frames[tick]
        text(x, 235, f"REVISED PLAYER   /   {tick / FPS:.1f} s", "meta", style["MUTED"])
        page.paste(camera["picture"](photo, (640, 400)), (x, 255))
        quote = "“" + plan["cases"][name]["description"] + "”"
        lines = [""]
        for word in quote.split():
            longer = (lines[-1] + " " + word).strip()
            if faces["name"].getlength(longer) > 504:
                lines.append(word)
            else:
                lines[-1] = longer
        assert len(lines) <= 4 and " ".join(lines) == quote
        for i, line in enumerate(lines):
            text(x, 683 + 41 * i, line, "name", style["BLUE"], 504)
    yield page.tobytes(), 92


def mark(pen, x, row):
    # The recorded 640×400 view is fitted inside a 504×378 panel with vertical padding.
    action, params = row["tool"], row["params"]

    def screen(px, py):
        assert 0 <= px < 640 and 0 <= py < 400
        return x + round(px * 504 / 640), 325 + 32 + round(py * 315 / 400)

    sx, sy = screen(params["x"], params["y"])
    if action == "click":
        pen.ellipse((sx - 9, sy - 9, sx + 9, sy + 9), outline="white", width=3)
        return
    assert action == "drag"
    tx, ty = screen(params["x2"], params["y2"])
    distance = hypot(tx - sx, ty - sy)
    dx, dy = (tx - sx) / distance, (ty - sy) / distance
    pen.ellipse((sx - 9, sy - 9, sx + 9, sy + 9), outline="white", width=3)
    pen.line((sx + 9 * dx, sy + 9 * dy, tx, ty), "white", 3)
    for sign in (-1, 1):
        pen.line((tx, ty, tx - 14 * dx + sign * 9 * dy, ty - 14 * dy - sign * 9 * dx), "white", 4)


def clip(name, case, pair, style, faces, camera, instruction):
    base, draw, text = style["page"](faces, TITLES[name])
    instruction(text, faces, 149, "DESCRIPTION", case["description"], style["BLUE"])
    instruction(text, faces, 223, "CONTROLS", case["controls"], style["INK"])
    draw.rectangle((36, 813, 1084, 819), "#dce5ee")
    pauses = {4: 22, 596: 20}
    for role, (x, label, color) in style["PANELS"].items():
        text(x, 307, label, "name", color)
        frames, first = pair[role]
        if first:
            pauses[first["frame"]] = 39
        lit = next((tick for tick, (_, _, value) in frames.items() if value), None)
        if lit:
            pauses.setdefault(lit, 20)
    for tick in range(4, 600, 4):
        frame = base.copy()
        pen = ImageDraw.Draw(frame)
        stamp = "PAUSED" if tick in pauses else "4× SPEED"
        pen.rectangle((36, 813, 36 + round(1048 * tick / 596), 819), style["BLUE"])
        for role, (x, _, color) in style["PANELS"].items():
            frames, first = pair[role]
            photo, commands, count = frames[tick]
            frame.paste(camera["picture"](photo, (640, 400)), (x, 325))
            if first and first["frame"] == tick:
                mark(pen, x, first)
                stamp = "PAUSED   /   WHITE ARROW SHOWS REQUESTED DRAG" if name == "drag" else (
                    "PAUSED   /   WHITE RING SHOWS REQUESTED CLICK")
            unit = "verified drop" if name == "drag" else "target hit"
            score = f"{count} {unit}" + ("" if count == 1 else "s")
            caption = "Requested    " + commands if commands else "No input requested"
            assert faces["body"].getlength(caption) <= 504
            pen.text((x, 751), score, font=faces["value"], fill=color, anchor="ls")
            pen.text((x, 790), caption, font=faces["body"], fill=style["MUTED"], anchor="ls")
        pen.text((1084, 43), stamp, font=faces["meta"], fill=style["MUTED"], anchor="rs")
        pen.text((1084, 104), f"{tick / FPS:.1f} / 30 s", font=faces["clock"], fill=style["INK"], anchor="rs")
        yield frame.tobytes(), pauses.get(tick, 1)


def summary(report, style, faces):
    page, draw, text = style["page"](faces, "After 30 seconds per game")
    text(36, 167, "The referee checks each drop and hit against the lights in the game.", "body", style["MUTED"])
    for i, (name, pair) in enumerate(report["games"].items()):
        y = 265 + i * 283
        text(36, y, style["METRICS"][name], "name")
        target = pair["trial"]["outcome"]["target"]
        text(1084, y, f"Goal   {target}", "name", style["MUTED"], 240, "rs")
        scale = max(target, *(card["outcome"]["count"] for card in pair.values()))
        for j, (role, (_, label, color)) in enumerate(style["PANELS"].items()):
            value = pair[role]["outcome"]["count"]
            baseline = y + 79 + j * 70
            text(36, baseline, label, "body", color)
            draw.rectangle((280, baseline - 23, 978, baseline), "#e3eaf2")
            if value:
                draw.rectangle((280, baseline - 23, 280 + round(698 * value / scale), baseline), color)
            text(1084, baseline, str(value), "value", color, 92, "rs")
        draw.line((36, y + 204, 1084, y + 204), "#c6d3e1", 2)
    yield page.tobytes(), 82


def encode(clips, output):
    frames = 0
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "gestures.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(movie)]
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
                sha256=digest(output))


def wording(lab, report, style, faces):
    """Show a field substitution only when the notebook and recorded inputs agree."""
    results = json.loads((lab / "results.json").read_bytes())
    assert results["notebooks"]["trial"] == report["games"]["aim"]["trial"]["notebook"]
    rows = []
    for label, name in (("New wording", "trial-pointer"), ("Restore the controls", "trial-restored-controls"),
                        ("Restore the goal", "trial-restored-description")):
        sample = json.loads((lab / (name + ".json")).read_bytes())
        assert sample["notebook"] == results["notebooks"]["trial"]
        if not rows:
            original = sample
        for game, case in sample["cases"].items():
            assert case["requests"] == original["cases"][game]["requests"]
        score = sample["totals"]["equivalent"]
        assert score["attempts"] == 20
        rows.append((label, score["matched"]))
    assert rows[0][1] == results["results"]["pointer"]["trial"]
    page, draw, text = style["page"](faces, "What changed when I reworded it?")
    text(36, 172, "20 new instructions. A match takes 40 correct decisions in a row.", "body")
    for i, (label, value) in enumerate(rows):
        y = 288 + 147 * i
        text(36, y, label, "name", style["INK"], 760)
        text(1084, y, f"{value} / 20", "name", style["BLUE"], 235, "rs")
        draw.rectangle((36, y + 29, 1084, y + 57), "#e3eaf2")
        draw.rectangle((36, y + 29, 36 + round(1048 * value / 20), y + 57), style["BLUE"])
    waits = results["incompatible"]["trial"]
    text(36, 743, f"It waited on {waits} of 20 restricted starts. I required all 20.", "body")
    text(36, 798, "I kept the previous player for practice.", "name", style["BLUE"])
    yield page.tobytes(), 154


def render(lab, benchmarks, fonts, output, show_wording=False):
    plan, report = judge["checked"](lab, benchmarks)
    style = driver["previous"](benchmarks, "film.py")
    source = benchmarks / "rewritten-controls/film.py"
    assert digest(source) == style["FILM"]
    camera = run_path(str(source))
    prior = camera["previous_film"](fonts)
    typeset = benchmarks / "number-instructions/film.py"
    assert digest(typeset) == "3ba107fd567ba5928f3ca19f939814875737e610f4cac82d20e761fb9667aebd"
    instruction = run_path(str(typeset))["instruction"]
    faces = style["fonts"](fonts)
    recordings = {name: streams(lab, case, report["games"][name], name, camera, prior)
                  for name, case in plan["cases"].items()}
    clips = [introduction(plan, recordings, style, faces, camera)]
    for name, case in plan["cases"].items():
        clips.append(clip(name, case, recordings[name], style, faces, camera, instruction))
    clips.append(summary(report, style, faces))
    if show_wording:
        clips.append(wording(lab, report, style, faces))
    return dict(encode(clips, output), comparison_sha256=digest(lab / "comparison.json"),
                freeze_sha256=report["freeze_sha256"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "fonts", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    cli.add_argument("--wording", action="store_true", help="Include the revision's field substitution results")
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.benchmarks, args.fonts, args.output, args.wording), indent=2))
