"""Render two synchronized Sokoban recordings and the results of all fifteen pairs.

python -I -B film.py LAB BENCHMARKS SITE_FONTS OUTPUT.mp4

Requires Pillow and FFmpeg with libx264. Use the retained freeze.json,
results.json and pairs/ with the public checkout's benchmarks and site/fonts.
"""
from argparse import ArgumentParser, RawDescriptionHelpFormatter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


CAMERA_FILM = "be181ba18039ffa22c40105b3eac0e74d37b5eb7500b93d673e4fc96eada2fd4"
FPS, END = 20, 396
SIZE = (936, 868)
INK, MUTED, BLUE, RULE = "#172e47", "#425b72", "#174dc9", "#d7e1eb"
SIDES = {"parent": (36, "Ranked player #389", INK), "trial": (482, "Crate fix", BLUE)}
EARLIER = ("original", "goal1", "goal2", "goal3", "goal4", "goal5", "goal6",
           "combined1", "combined2", "numbers1", "numbers2")
UNSEEN = ("unseen1", "unseen2", "unseen3", "unseen4")


def load(lab, benchmarks):
    source = benchmarks / "rewritten-objectives/film.py"
    assert sha256(source.read_bytes()).hexdigest() == CAMERA_FILM
    prior = run_path(str(source))
    source = benchmarks / "board-starts/film_starts.py"
    prior["checked"](source, prior["BOARD_FILM"])
    board = run_path(str(source))
    report = json.loads((lab / "results.json").read_bytes())
    plan = json.loads(prior["checked"](lab / "freeze.json", report["freeze_sha256"]))
    cases, games = plan["cases"], report["games"]
    assert cases.keys() == games.keys() == set(EARLIER + UNSEEN)
    cameras = {}
    openings = set()
    for name, case in cases.items():
        assert case["seconds"] == 20 and case["viewport"] == [960, 800]
        assert case["seed"] == cases["original"]["seed"]
        for role in SIDES:
            card = games[name][role]
            assert card["notebook"] == plan["notebooks"][role]
            assert card["first"] == games["original"]["parent"]["first"]
            folder = lab / "pairs" / f"{name}-{role}"
            camera = prior["camera"](folder, case, card)
            _, frames, outcome = camera
            assert len(frames) == END
            if outcome:
                openings.add(outcome["opening"])
                assert outcome["crates"] == 7
                win = outcome["win"]
                if win:
                    assert win == outcome["actions"][-1] and win["parked"] == 7
                    assert win["seconds"] == win["frame"] / FPS
                    assert win["confirmed"] == frames[win["frame"] + 1]
            else:
                assert card["start"] is None and len(set(frames.values())) == 1
            assert card["target_met"] is bool(outcome.get("win"))
            cameras[name, role] = camera
    assert len(openings) <= 1
    return board, cases, games, cameras


def fonts(folder):
    styles = {"meta": ("barlow-semibold", 23), "title": ("dm-sans-bold", 44),
              "clock": ("barlow-semibold", 39), "name": ("dm-sans-bold", 28),
              "note": ("dm-sans", 25), "value": ("barlow-semibold", 34)}
    return {key: ImageFont.truetype(str(folder / (name + ".ttf")), size)
            for key, (name, size) in styles.items()}


def page(faces, title):
    image = Image.new("RGB", SIZE, "white")
    pen = ImageDraw.Draw(image)
    pen.text((36, 43), "SDCP   /   KAGGLE PRACTICE   /   SOKOBAN",
             font=faces["meta"], fill=BLUE, anchor="ls")
    pen.text((34, 104), title, font=faces["title"], fill=INK, anchor="ls")
    return image, pen


def instruction(pen, face, description, original):
    """Keep the full description, with the original restriction on its own line."""
    quote = "“" + description + "”"
    for size in range(29, 19, -1):
        font = face.font_variant(size=size)
        if original:
            lines = quote.replace(". Crates ", ".\nCrates ").splitlines()
        else:
            lines = [""]
            for word in quote.split():
                line = (lines[-1] + " " + word).strip()
                if font.getlength(line) > 840:
                    lines.append(word)
                else:
                    lines[-1] = line
        if len(lines) * (size + 4) <= 106 and all(font.getlength(line) <= 840 for line in lines):
            break
    else:
        raise ValueError("Instruction does not fit in the frame")
    assert " ".join(lines) == quote
    pen.line((36, 139, 36, 234), BLUE, width=4)
    for i, line in enumerate(lines):
        y = round(185 + (i - (len(lines) - 1) / 2) * (size + 4))
        if original and i == 1:
            left = 54 + font.getlength(line[:line.index("through walls")])
            pen.rectangle((left - 2, y - 15, 54 + font.getlength(line), y + 19), "#ffedac")
        pen.text((54, y), line, font=font, fill=INK, anchor="lm")


def timeline(pair, speed):
    """Hold on the opening board, then cut any idle tail to the last camera tick."""
    outcomes = [card["outcome"] for card in pair.values() if card["outcome"]]
    opening = max((o["first_board"] for o in outcomes), default=4)
    end = max((o["win"]["frame"] if o["win"] else END for o in outcomes), default=opening)
    stop = min(END, max(4 * FPS, end + FPS))
    yield 4, FPS, "OPENING"
    for tick in range(5, opening):
        yield tick, 1, "OPENING"
    yield opening, 2 * FPS, "PAUSED"
    for tick in range(opening + speed, stop, speed):
        yield tick, 1, "REAL TIME" if speed == 1 else "2× SPEED"
    yield END, 2 * FPS, "LAST FRAME"


def status(outcome, tick):
    if not outcome or tick < outcome["first_board"]:
        return "Never started" if tick == END else "At the start screen"
    win = outcome["win"]
    if win and tick >= win["frame"]:
        return f'7 crates parked in {win["frame"] / FPS:g} s'
    parked = next((move["parked"] for move in reversed(outcome["actions"])
                   if move["frame"] <= tick), None)
    if parked is None:
        return "Board open" if tick < END else "No confirmed moves"
    return f"{parked} of 7 crates parked"


def clip(faces, board, cases, games, cameras, name, speed):
    original = name == "original"
    base, pen = page(faces, "Which pushes are legal?" if original else "Same board, new wording")
    case = cases[name]
    instruction(pen, faces["note"], case["description"], original)
    if not original:
        note = "I froze both players before the writer drafted this version."
    elif games[name]["parent"]["outcome"] is None:
        note = "The ranked player read the wall rule as a ban on every push."
    else:
        note = "Both players got the original instructions."
    pen.text((36, 276), note, font=faces["note"], fill=MUTED, anchor="ls")
    for x, label, color in SIDES.values():
        pen.text((x, 328), label, font=faces["name"], fill=color, anchor="ls")
    pen.rectangle((36, 835, 900, 841), RULE)
    for tick, repeat, pace in timeline(games[name], speed):
        frame = base.copy()
        draw = ImageDraw.Draw(frame)
        draw.text((900, 43), "GAME CLOCK   /   " + pace, font=faces["meta"], fill=MUTED, anchor="rs")
        draw.text((900, 104), f"{tick / FPS:.2f} / 20 s", font=faces["clock"], fill=INK, anchor="rs")
        draw.rectangle((36, 835, 36 + round(864 * tick / END), 841), BLUE)
        for role, (x, _, color) in SIDES.items():
            folder, frames, outcome = cameras[name, role]
            opened = outcome and tick >= outcome["first_board"]
            box = board["GAMES"]["walk"][1] if opened else None
            path = folder / "pictures" / (frames[tick] + ".jpg")
            frame.paste(board["crop"](path, tuple(case["viewport"]), box), (x, 345))
            value = status(outcome, tick)
            assert faces["value"].getlength(value) <= board["SIDE"]
            draw.text((x, 810), value, font=faces["value"], fill=color, anchor="ls")
        yield frame.tobytes(), repeat


def summary(faces, games):
    frame, pen = page(faces, "One board, 15 versions of the rules")
    pen.text((36, 162), "Each player had 20 seconds to park all seven crates.",
             font=faces["note"], fill=MUTED, anchor="ls")
    pen.text((36, 260), "Wins", font=faces["name"], fill=INK, anchor="ls")
    columns = {"parent": 481, "trial": 781}
    for role, x in columns.items():
        _, player, color = SIDES[role]
        pen.text((x, 260), player, font=faces["name"], fill=color, anchor="ms")
    groups = (("Original", EARLIER[:1]), ("Earlier rewrites", EARLIER[1:]),
              ("Unseen rewrites", UNSEEN), ("All versions", EARLIER + UNSEEN))
    for i, (label, names) in enumerate(groups):
        y = 354 + 108 * i
        pen.line((36, y - 65, 900, y - 65), RULE, width=2)
        total = i == len(groups) - 1
        pen.text((36, y), label, font=faces["name" if total else "note"], fill=INK, anchor="ls")
        for role, x in columns.items():
            wins = sum(games[name][role]["target_met"] for name in names)
            pen.text((x, y), f"{wins} of {len(names)}", font=faces["title" if total else "value"],
                     fill=SIDES[role][2], anchor="ms")
    pen.text((36, 789), "Two writers supplied four new versions after I froze the code.",
             font=faces["note"], fill=MUTED, anchor="ls")
    yield frame.tobytes(), 6 * FPS


def render(lab, benchmarks, font_dir, output):
    board, cases, games, cameras = load(lab, benchmarks)
    faces = fonts(font_dir)
    clips = (clip(faces, board, cases, games, cameras, "original", 1),
             clip(faces, board, cases, games, cameras, "unseen1", 2), summary(faces, games))
    frames = 0
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "sokoban.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", "-metadata", "comment=" + board["LICENSE"], str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for shots in clips:
                for pixels, repeat in shots:
                    for _ in range(repeat):
                        encoder.stdin.write(pixels)
                    frames += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=frames, fps=FPS, seconds=frames / FPS, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for field in ("lab", "benchmarks", "fonts", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.benchmarks, args.fonts, args.output)))
