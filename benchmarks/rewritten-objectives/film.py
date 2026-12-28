"""Render the paired practice cameras on one clock per game.

python3 -I -B film.py LAB SITE_FONTS objectives.mp4

Use LAB/freeze.json, comparison.json and pairs/ from the comparison. The site
fonts and the board-starts camera crops come from the same public checkout.
Requires Pillow and FFmpeg with libx264. Each clip runs at 4× game speed, with
both players held together at the first decision and the last camera tick.
"""
from argparse import ArgumentParser, RawDescriptionHelpFormatter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


BOARD_FILM = "723e7d16ca50ffd74aa7e05f1cd0341984412b6128b7942a5f797e6ab90c43e3"
FPS = 20
SIZE = (928, 842)
INK, SUB, BLUE = "#172e47", "#425b72", "#174dc9"
PANELS = {
    "parent": (32, "Previous player", INK),
    "trial": (478, "Revised player", BLUE),
}


def checked(path, digest):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == digest, path
    return data


def camera(folder, case, card):
    evidence = card["evidence"]
    packets = json.loads(checked(folder / "pictures.json", evidence["pictures.json"]))
    turns = checked(folder / "turns.jsonl", evidence["turns.jsonl"]).splitlines()
    assert len(packets) == len(turns) == card["steps"] == case["seconds"] * 5 - 1
    assert card["receipts"] == len(turns) - 1 and card["seed"] == case["seed"]
    info = packets[0]["info"]
    assert info["fps"] == FPS and info["grid_frames"] == 4
    assert [info["width"], info["height"]] == case["viewport"]
    assert all(info[key] == case[key] for key in ("controls", "description"))

    frames = {}
    for packet, line in zip(packets, turns, strict=True):
        row = json.loads(line)
        frame = row["frame"]
        assert frame == len(frames) + 4 == packet["frame"] and len(packet["recent"]) == 4
        for seconds, key in packet["recent"]:
            tick = len(frames) + 1
            assert seconds == tick / FPS
            frames[tick] = key
        assert frames[frame] == row["image_sha256"] == packet["image"]
    assert frames[1] == card["first"] and len(frames) == card["pictures"]
    result = card.get("outcome") or {}
    if result.get("first_board"):
        assert frames[result["first_board"]] == result["opening"]
    for event in result.get("history", result.get("actions", [])):
        assert frames[event["frame"]] == event.get("image", event.get("after"))
    return folder, frames, result


def status(name, result, tick, original_screen, movement):
    if not result.get("first_board") or tick < result["first_board"]:
        return "At the start screen" if original_screen else "Waiting for the board"
    if name == "walk" and result.get("win") and tick >= result["win"]["frame"]:
        win = result["win"]
        return f'{win["parked"]} crates parked in {win["frame"] / FPS:g} s'
    if name == "field":
        end = result["terminal"]
        if end and tick >= end["frame"]:
            return "Board cleared" if end["heading"] == "win" else "Hit a mine"
        if tick >= result["scored_at"]:
            return f'{result["revealed"]} safe squares'
    if name in ("columns", "discs") and result["terminal"] and tick >= result["last"]["frame"]:
        label = {"player win": "Won", "computer win": "Lost", "draw": "Draw"}[result["outcome"]]
        if name == "columns":
            return f'{label} after {result["player_moves"]} drops'
        score = result["last_visible_count"]
        return f'{label} {score["black"]}–{score["white"]}'
    return movement(name, result, tick) or "No move yet"


def quote(text, fonts):
    """Keep the full wording when possible. Mark any cut at a word boundary."""
    for size in range(29, 24, -1):
        font = ImageFont.truetype(str(fonts / "dm-sans.ttf"), size)
        lines = [""]
        for word in text.split():
            line = (lines[-1] + " " + word).strip()
            if font.getlength(line) > 785:
                lines.append(word)
            else:
                lines[-1] = line
        if len(lines) <= 3:
            break
    if len(lines) > 3:
        lines = lines[:3]
        lines[-1] += "…"
    lines[0] = "“" + lines[0]
    lines[-1] += "”"
    assert all(font.getlength(line) <= 838 for line in lines)
    return lines, font


def clip(lab, fonts, board, plan, report, name):
    case = plan["cases"][name]
    cameras = {}
    for role in PANELS:
        card = report["games"][name][role]
        assert card["notebook"] == plan["notebooks"][role]
        cameras[role] = camera(lab / "pairs" / (name + "-" + role), case, card)
    assert cameras["parent"][1][1] == cameras["trial"][1][1]
    end = len(cameras["parent"][1])
    assert end == len(cameras["trial"][1])

    def font(family, size):
        return ImageFont.truetype(str(fonts / (family + ".ttf")), size)

    title, label = font("dm-sans-bold", 44), font("dm-sans-bold", 28)
    tag, note = font("barlow-semibold", 22), font("dm-sans", 23)
    clock, value = font("barlow-semibold", 43), font("barlow-semibold", 32)
    game, box = board["GAMES"][name]
    canvas = Image.new("RGB", SIZE, "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((32, 41), "SDCP   /   KAGGLE PRACTICE", fill=BLUE, font=tag, anchor="ls")
    draw.text((30, 94), game, fill=INK, font=title, anchor="ls")
    draw.text((32, 137), "Same game and controls. Both players got this rewritten goal.",
              fill=SUB, font=note, anchor="ls")
    lines, face = quote(case["description"], fonts)
    draw.line((33, 161, 33, 255), fill=BLUE, width=4)
    for i, line in enumerate(lines):
        draw.text((52, 208 + (i - (len(lines) - 1) / 2) * 35), line, fill=INK, font=face, anchor="lm")
    for x, player, color in PANELS.values():
        draw.text((x, 303), player, fill=color, font=label, anchor="ls")
    draw.rectangle((32, 805, 896, 810), fill="#dce5ee")

    for tick in range(4, end + 1, 4):
        frame = canvas.copy()
        draw = ImageDraw.Draw(frame)
        hold = tick in (4, end)
        speed = "GAME CLOCK" if hold else "GAME CLOCK   /   4× SPEED"
        draw.text((896, 41), speed, font=tag, fill=SUB, anchor="rs")
        draw.text((896, 94), f"{tick / FPS:.1f} s", font=clock, fill=INK, anchor="rs")
        draw.rectangle((32, 805, 32 + round(864 * tick / end), 810), fill=BLUE)
        for role, (x, _, color) in PANELS.items():
            folder, frames, result = cameras[role]
            key = frames[tick]
            opened = result.get("first_board")
            crop = box if opened and tick >= opened else None
            image = board["crop"](folder / "pictures" / (key + ".jpg"), tuple(case["viewport"]), crop)
            frame.paste(image, (x, 321))
            message = status(name, result, tick, key == frames[1], board["status"])
            assert value.getlength(message) <= board["SIDE"]
            draw.text((x, 782), message, font=value, fill=color, anchor="ls")
        yield frame.tobytes(), FPS if hold else 1


def render(lab, fonts, output):
    source = fonts.resolve().parents[1] / "benchmarks/board-starts/film_starts.py"
    checked(source, BOARD_FILM)
    board = run_path(str(source))
    report = json.loads((lab / "comparison.json").read_bytes())
    plan = json.loads(checked(lab / "freeze.json", report["freeze_sha256"]))
    assert plan["cases"].keys() == board["GAMES"].keys() == report["games"].keys()
    total = 0
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "comparison.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", "-metadata", "comment=" + board["LICENSE"], str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for name in board["GAMES"]:
                for pixels, repeat in clip(lab, fonts, board, plan, report, name):
                    for _ in range(repeat):
                        encoder.stdin.write(pixels)
                    total += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=total, seconds=total / FPS, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for field in ("lab", "fonts", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.fonts, args.output)))
