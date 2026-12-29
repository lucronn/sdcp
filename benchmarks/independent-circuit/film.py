"""Render a paired replay and the independent example that verified each game's controls."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


judge = run_path(str(Path(__file__).with_name("grade.py")))
read, digest = judge["read"], judge["digest"]
SIZE, FPS = (1360, 960), 20
PAPER, INK, SUB = "#f6f7fa", "#101f35", "#445773"
BLUE, GREEN = "#244bd4", "#00705f"
PLAYERS = {"ranked": (32, "Ranked entry", INK), "practice": (688, "Practice #385", BLUE)}


def fonts(folder):
    def face(size, filename="dm-sans-bold"):
        return ImageFont.truetype(str(folder / (filename + ".ttf")), size)
    return dict(title=face(54), name=face(33), large=face(42), label=face(25, "barlow-semibold"),
                text=face(27, "dm-sans"), detail=face(24, "dm-sans"), bold=face(27))


def page(faces, title):
    frame = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(frame)
    def text(x, y, content, font, color=INK, width=1296, anchor="ls"):
        if faces[font].getlength(content) > width:
            raise ValueError(f"Caption too long: {content}")
        draw.text((x, y), content, font=faces[font], fill=color, anchor=anchor)
    text(32, 42, "SDCP    /    KAGGLE PRACTICE", "label", BLUE)
    text(30, 109, title, "title")
    return frame, draw, text


def paragraph(draw, faces, x, y, content, width):
    lines = [""]
    for word in content.split():
        longer = (lines[-1] + " " + word).strip()
        if faces["text"].getlength(longer) > width:
            lines.append(word)
        else:
            lines[-1] = longer
    if len(lines) > 3:
        raise ValueError("Goal needs more room")
    for index, line in enumerate(lines):
        draw.text((x, y + 34 * index), line, font=faces["text"], fill=INK, anchor="ls")


def camera(lab, name, role, card):
    folder = lab / "pairs" / f"{name}-{role}"
    for key, pin in card["evidence"].items():
        assert digest(folder / key) == pin
    frames = {}
    for shot in read(folder / "pictures.json"):
        for seconds, key in shot["recent"]:
            frames[round(seconds * FPS)] = folder / "pictures" / (key + ".jpg")
    assert list(frames) == list(range(1, card["pictures"] + 1))
    rows = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    assert len(rows) == card["steps"]
    return frames, rows


def picture(path, width=640):
    assert digest(path) == path.stem
    with Image.open(path) as photo:
        return photo.convert("RGB").resize((width, round(width * 400 / 640)), Image.Resampling.LANCZOS)


def request(row):
    tool, params = row["tool"], row["params"]
    if tool == "press_key":
        return params["key"]
    if tool == "click":
        return f"Click ({params['x']}, {params['y']})"
    if tool == "drag":
        return f"Drag to ({params['x2']}, {params['y2']})"
    return tool.replace("_", " ").title()


def introduction(lab, faces, plan, controls):
    frame, _, text = page(faces, "Can the new player handle six unseen games?")
    text(32, 172, "I froze both players before three independent authors built the games.", "name")
    for i, (name, case) in enumerate(plan["cases"].items()):
        frames, _ = camera(lab, name, "proof", controls["observations"][name])
        x, y = 32 + 436 * (i % 3), 220 + 317 * (i // 3)
        frame.paste(picture(frames[4], 420), (x, y))
        text(x, y + 296, case["registry"]["title"], "bold", INK, 420)
    text(32, 917, "30 seconds each   /   Same opening, seed and rules   /   Each white light is one point.", "text", SUB)
    yield frame.tobytes(), 84


def clip(lab, faces, case, proof, result):
    name = case["game"]
    base, draw, text = page(faces, case["registry"]["title"])
    text(1328, 42, "BOTH PLAYERS    /    4× SPEED", "label", SUB, 460, "rs")
    frames, rows = {}, {}
    for role, (x, title, color) in PLAYERS.items():
        text(x, 174, title, "name", color)
        frames[role], rows[role] = camera(lab, name, role, result["players"][role])
    examples, program = camera(lab, name, "proof", proof)
    proof_actions = "   →   ".join(request(row) for row in program if row["tool"] != "skip")
    draw.rounded_rectangle((32, 686, 1328, 928), radius=16, fill="#e7edf5")
    text(398, 741, "OPENING CHECK    /    1× SPEED", "label", GREEN)
    paragraph(draw, faces, 398, 785, case["registry"]["description"], 890)
    text(398, 901, proof_actions, "bold", INK, 890)
    count = dict.fromkeys(PLAYERS, 0)
    for i, tick in enumerate(range(4, 600, 4)):
        frame = base.copy()
        draw = ImageDraw.Draw(frame)
        draw.text((1328, 108), f"{tick/FPS:.1f} / 30 s", font=faces["large"], fill=SUB, anchor="rs")
        for role, (x, title, color) in PLAYERS.items():
            card = result["players"][role]
            score = sum(item["frame"] <= tick for item in card["events"])
            draw.text((x + 638, 174), f"{score} / 8", font=faces["name"], fill=color, anchor="rs")
            frame.paste(picture(frames[role][tick]), (x, 196))
            row = rows[role][i]
            assert row["frame"] == tick
            active = row["tool"] != "skip"
            count[role] += int(active)
            status = request(row) if active else "Wait"
            draw.text((x, 641), status, font=faces["bold"], fill=color if active else SUB, anchor="ls")
            total = f"{count[role]} input" + ("" if count[role] == 1 else "s")
            draw.text((x + 638, 641), total, font=faces["text"], fill=SUB, anchor="rs")
        example_tick = min(i + 1, len(examples))
        frame.paste(picture(examples[example_tick], 320), (54, 707))
        if proof["events"][0]["frame"] <= example_tick:
            draw.text((1302, 741), "1 POINT VERIFIED", font=faces["label"], fill=GREEN, anchor="rs")
        draw.rectangle((32, 664, 32 + round(tick / 596 * 1296), 669), fill=BLUE)
        yield frame.tobytes(), 24 if tick == 596 else 1
    assert all(count[k] == result["players"][k]["active"] for k in PLAYERS)


def summary(faces, plan, results):
    frame, draw, text = page(faces, "How many games did each player score in?")
    text(32, 184, "Visible progress", "bold", SUB)
    for x, (_, title, color) in zip((970, 1328), PLAYERS.values(), strict=True):
        text(x, 184, title, "bold", color, 320, "rs")
    for i, (name, game) in enumerate(results["games"].items()):
        y = 258 + 80 * i
        draw.line((32, y - 50, 1328, y - 50), "#c6d0dd", 2)
        text(32, y, plan["cases"][name]["registry"]["title"], "name")
        for x, (role, (_, _, color)) in zip((970, 1328), PLAYERS.items(), strict=True):
            value = game["players"][role]["score"]
            text(x, y, f"{value} / 8", "name", color, 230, "rs")
    draw.rectangle((32, 699, 1328, 810), fill=INK)
    text(54, 769, "Games with a point", "name", "white")
    for x, role in zip((970, 1306), PLAYERS, strict=True):
        text(x, 769, f"{len(results['progress'][role])} / 6", "large", "white", 230, "rs")
    text(32, 881, "Every opening check scored. Each player had one attempt per game.", "text", SUB)
    text(32, 924, "Local practice   /   Last ranked submission on Kaggle   0.164", "label", BLUE)
    yield frame.tobytes(), 120


def render(lab, benchmarks, kit, registration, output):
    plan, controls = read(lab / "registration.json"), read(lab / "controls.json")
    results = judge["compare"](lab, benchmarks, kit, registration)
    assert results == read(lab / "results.json")
    faces = fonts(benchmarks.parent / "site/fonts")
    scenes = [introduction(lab, faces, plan, controls)]
    for name, case in plan["cases"].items():
        scenes.append(clip(lab, faces, case, controls["observations"][name], results["games"][name]))
    scenes.append(summary(faces, plan, results))
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "circuit.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(movie)]
        total = 0
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for scene in scenes:
                for frame, repeat in scene:
                    for _ in range(repeat):
                        encoder.stdin.write(frame)
                    total += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(size=SIZE, fps=FPS, frames=total, seconds=total / FPS, bytes=output.stat().st_size,
                sha256=digest(output), registration=registration, results=digest(lab / "results.json"))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("--registration", required=True)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Use assertions and a fresh output path")
    print(json.dumps(render(args.lab, args.benchmarks, args.kit, args.registration, args.output), indent=2))
