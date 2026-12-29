"""Render synchronized practice cameras with the actual two-field instructions.

python -I -B film.py LAB BENCHMARKS SITE_FONTS OUTPUT.mp4
"""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont


judge = run_path(str(Path(__file__).with_name("compare.py")))
driver = judge["driver"]
digest = driver["digest"]
FILM = "f9a3268cb9719e2ab63863e794b66408424189fd32e277f04462feb06ab81220"
INK, MUTED, BLUE, PALE = "#142c46", "#405970", "#174dc9", "#e4efff"
PANELS = {"parent": (36, "Previous player", INK), "trial": (580, "Revised player", BLUE)}
METRICS = {"memory": "Completed rounds", "flight": "Best flight score",
           "drag": "Verified drops", "aim": "Targets hit"}


def fonts(folder):
    specs = {"meta": ("barlow-semibold", 24), "title": ("dm-sans-bold", 49), "body": ("dm-sans", 26),
             "brief": ("dm-sans", 22), "highlight": ("dm-sans-bold", 28), "name": ("dm-sans-bold", 32),
             "value": ("barlow-semibold", 39), "clock": ("barlow-semibold", 44)}
    return {key: ImageFont.truetype(str(folder / (file + ".ttf")), size)
            for key, (file, size) in specs.items()}


def page(faces, title):
    image = Image.new("RGB", (1120, 854), "white")
    draw = ImageDraw.Draw(image)

    def text(x, y, content, style, color=INK, width=1048, anchor="ls"):
        face = faces[style]
        assert face.getlength(content) <= width, content
        draw.text((x, y), content, fill=color, font=face, anchor=anchor)

    text(36, 43, "SDCP   /   KAGGLE PRACTICE", "meta", BLUE)
    text(34, 104, title, "title")
    return image, draw, text


def highlight(draw, text, faces, x, y, sentence):
    width = round(faces["highlight"].getlength(sentence))
    draw.rounded_rectangle((x - 10, y - 32, x + width + 10, y + 10), 7, PALE)
    text(x, y, sentence, "highlight", BLUE)


def introduction(faces, case):
    """The highlighted words travel between fields. Both players get the final layout."""
    for frame in range(17):
        position = frame / 16
        ease = position * position * (3 - 2 * position)
        image, draw, text = page(faces, "I moved the start instruction.")
        draw.line((36, 192, 1084, 192), "#c6d3e1", 2)
        text(36, 267, "DESCRIPTION", "meta", MUTED, 150)
        text(206, 267, case["original_description"], "name", INK, 875)
        draw.line((36, 419, 1084, 419), "#c6d3e1", 2)
        text(36, 494, "CONTROLS", "meta", MUTED, 150)
        text(206, 559, case["controls"], "name", INK, 875)
        highlight(draw, text, faces, 206, round(494 - 162 * ease), case["moved"])
        text(36, 776, "In all four games, both players got the edited instructions.", "name", BLUE)
        yield image.tobytes(), 26 if frame == 0 else 34 if frame == 16 else 1


def clip(faces, case, name, lab, pair, film, prior):
    title, unit, seconds = film["GAMES"][name]
    assert seconds == case["seconds"] and pair["parent"]["first"] == pair["trial"]["first"]
    cameras = {}
    for role in PANELS:
        folder = lab / "pairs" / f"{name}-{role}"
        cameras[role], _ = film["recording"](folder, case, pair[role], prior)
    image, draw, text = page(faces, title)
    text(36, 160, "DESCRIPTION", "meta", MUTED, 150)
    text(206, 160, case["original_description"], "brief", INK, 875)
    highlight(draw, text, faces, 206, 207, case["moved"])
    text(36, 253, "CONTROLS", "meta", MUTED, 150)
    text(206, 253, case["controls"], "brief", INK, 875)
    for x, label, color in PANELS.values():
        text(x, 307, label, "name", color)
    draw.rectangle((36, 813, 1084, 819), "#dce5ee")
    end = seconds * 20 - 4
    for tick in range(4, end + 1, 4):
        frame = image.copy()
        pen = ImageDraw.Draw(frame)
        stamp = "LAST PICTURE" if tick == end else "GAME CLOCK   /   4× SPEED"
        pen.text((1084, 43), stamp, font=faces["meta"], fill=MUTED, anchor="rs")
        pen.text((1084, 104), f"{tick / 20:.1f} / {seconds} s", font=faces["clock"], fill=INK, anchor="rs")
        pen.rectangle((36, 813, 36 + round(1048 * tick / end), 819), BLUE)
        for role, (x, _, color) in PANELS.items():
            path, actions, points = cameras[role][tick]
            frame.paste(film["picture"](path, tuple(case["viewport"])), (x, 325))
            score = f"{points} {unit}" + ("" if points == 1 else "s")
            if name == "flight":
                score = "Best flight   ·   " + score
            if name == "memory":
                score += " completed"
            line = "Requested    " + actions if actions else "No input requested"
            assert faces["body"].getlength(line) <= 504
            pen.text((x, 751), score, font=faces["value"], fill=color, anchor="ls")
            pen.text((x, 790), line, font=faces["body"], fill=MUTED, anchor="ls")
        yield frame.tobytes(), 14 if tick == end else 1


def results(faces, report):
    image, draw, text = page(faces, "Four practice games")
    for x, label, color in ((36, "Outcome", INK), (440, "Previous", INK),
                            (698, "Revised", BLUE), (942, "Target", MUTED)):
        text(x, 215, label, "name", color)
    for i, (name, label) in enumerate(METRICS.items()):
        y = 321 + i * 107
        pair = report["games"][name]
        draw.line((36, y - 70, 1084, y - 70), "#c6d3e1", 2)
        text(36, y, label, "name", INK, 390)
        text(448, y, str(pair["parent"]["outcome"]["count"]), "title")
        text(706, y, str(pair["trial"]["outcome"]["count"]), "title", BLUE)
        text(950, y, str(pair["trial"]["outcome"]["target"]), "title", MUTED)
    met = report["achieved"]["trial"]
    improved = len(report["improved"])
    text(36, 773, f"The revised player met {met} of 4 targets and improved in {improved} of 4 games.", "highlight")
    yield image.tobytes(), 90


def render(lab, benchmarks, fonts_dir, output):
    plan = driver["check"](lab, benchmarks)
    report = driver["read"](lab / "comparison.json")
    assert digest(lab / "browser-freeze.json") == report["freeze_sha256"]
    assert digest(Path(__file__).with_name("compare.py")) == report["grader"]
    assert all(report[k] == v for k, v in judge["decision"](report["games"]).items())
    for name, pair in report["games"].items():
        for role, card in pair.items():
            assert card["notebook"] == plan["notebooks"][role]
            assert card["outcome"]["target"] == plan["cases"][name]["target"]
            assert card["target_met"] == (card["outcome"]["count"] >= card["outcome"]["target"])
    source = benchmarks / "rewritten-controls/film.py"
    assert digest(source) == FILM
    film = run_path(str(source))
    prior = film["previous_film"](fonts_dir)
    faces = fonts(fonts_dir)
    clips = [introduction(faces, plan["cases"]["memory"])]
    clips.extend(clip(faces, case, name, lab, report["games"][name], film, prior)
                 for name, case in plan["cases"].items())
    clips.append(results(faces, report))
    return dict(film["encode"](clips, output), fps=20, size=film["SIZE"],
                comparison_sha256=digest(lab / "comparison.json"), freeze_sha256=report["freeze_sha256"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "fonts", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.benchmarks, args.fonts, args.output), indent=2))
