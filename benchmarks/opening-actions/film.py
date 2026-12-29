"""Show both players on the same clock with the actual introductions from the practice cameras.

python -I -B film.py LAB BENCHMARKS SITE_FONTS OUTPUT.mp4
"""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


judge = run_path(str(Path(__file__).with_name("compare.py")))
driver = judge["driver"]


def opening(name, case):
    # These are excerpts for the film only. Both full fields appear during play.
    field = "controls" if name == "drag" else "description"
    sentence, _, _ = case[field].partition(". ")
    return sentence.removesuffix(".") + "."


def introduction(lab, plan, report, style, faces, camera):
    page, draw, text = style["page"](faces, "Can it get past the start screen?")
    text(36, 159, "Both players got the same rewrites from an earlier practice test.", "name", style["MUTED"])
    for i, (name, case) in enumerate(plan["cases"].items()):
        y = 193 + i * 158
        pair = report["games"][name]
        assert pair["parent"]["first"] == pair["trial"]["first"]
        path = lab / "pairs" / f"{name}-parent" / "pictures" / (pair["parent"]["first"] + ".jpg")
        image = camera["picture"](path, tuple(case["viewport"]))
        page.paste(image.resize((184, 138), Image.Resampling.LANCZOS), (36, y))
        text(253, y + 52, camera["GAMES"][name][0], "meta", style["MUTED"])
        text(252, y + 98, "“" + opening(name, case) + "”", "highlight", style["BLUE"], 832)
    return page.tobytes(), 75


def field(text, faces, style, y, label, value, start):
    """Wrap each complete instruction, highlighting the opening sentence in its actual field."""
    face = faces["body"]
    lines = []
    line = ""
    for word in value.split():
        longer = (line + " " + word).strip()
        if face.getlength(longer) > 875:
            lines.append(line)
            line = word
        else:
            line = longer
    lines.append(line)
    assert len(lines) <= 2 and " ".join(lines) == value
    text(36, y, label, "meta", style["MUTED"], 150)
    for line in lines:
        x = 206
        if line.startswith(start):
            text(x, y, start, "body", style["BLUE"], 875)
            x += face.getlength(start)
            line = line[len(start):]
        if line:
            text(x, y, line, "body", style["INK"], 1084 - x)
        y += 32


def clip(lab, name, case, pair, style, faces, camera, prior):
    title, unit, seconds = camera["GAMES"][name]
    assert seconds == case["seconds"]
    base, draw, text = style["page"](faces, title)
    start = opening(name, case)
    field(text, faces, style, 149, "DESCRIPTION", case["description"], start)
    field(text, faces, style, 223, "CONTROLS", case["controls"], start)
    draw.rectangle((36, 813, 1084, 819), "#dce5ee")
    streams = {}
    for role, (x, label, color) in style["PANELS"].items():
        text(x, 307, label, "name", color)
        folder = lab / "pairs" / f"{name}-{role}"
        streams[role], _ = camera["recording"](folder, case, pair[role], prior)
    end = 20 * seconds - 4
    for tick in range(4, end + 1, 4):
        page = base.copy()
        pen = ImageDraw.Draw(page)
        stamp = "LAST PICTURE" if tick == end else "GAME CLOCK   /   4× SPEED"
        pen.text((1084, 43), stamp, font=faces["meta"], fill=style["MUTED"], anchor="rs")
        pen.text((1084, 104), f"{tick / 20:.1f} / {seconds} s", font=faces["clock"], fill=style["INK"], anchor="rs")
        pen.rectangle((36, 813, 36 + round(1048 * tick / end), 819), style["BLUE"])
        for role, (x, _, color) in style["PANELS"].items():
            path, commands, points = streams[role][tick]
            page.paste(camera["picture"](path, tuple(case["viewport"])), (x, 325))
            score = f"{points} {unit}" + ("" if points == 1 else "s")
            if name == "flight":
                score = "Best flight   ·   " + score
            if name == "memory":
                score += " completed"
            line = "Requested    " + commands if commands else "No input requested"
            assert faces["body"].getlength(line) <= 504
            pen.text((x, 751), score, font=faces["value"], fill=color, anchor="ls")
            pen.text((x, 790), line, font=faces["body"], fill=style["MUTED"], anchor="ls")
        yield page.tobytes(), 14 if tick == end else 1


def render(lab, benchmarks, fonts, output):
    plan, report = judge["checked"](lab, benchmarks)
    style = driver["previous"](benchmarks, "film.py")
    source = benchmarks / "rewritten-controls/film.py"
    assert driver["digest"](source) == style["FILM"]
    camera = run_path(str(source))
    prior = camera["previous_film"](fonts)
    faces = style["fonts"](fonts)
    shots = [[introduction(lab, plan, report, style, faces, camera)]]
    for name, case in plan["cases"].items():
        shots.append(clip(lab, name, case, report["games"][name], style, faces, camera, prior))
    shots.append(style["results"](faces, report))
    return dict(camera["encode"](shots, output), fps=camera["FPS"], size=camera["SIZE"],
                comparison_sha256=driver["digest"](lab / "comparison.json"), freeze_sha256=report["freeze_sha256"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "fonts", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.benchmarks, args.fonts, args.output), indent=2))
