"""Compare matched organizer camera crops and acknowledged keyboard actions."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont


FONTS = next(folder for root in Path(__file__).resolve().parents
             for folder in (root / "demos/dashboard/fonts", root / "site/fonts")
             if (folder / "barlow-semibold.ttf").is_file())
INK, MUTED, RULE, TEAL = "#182e45", "#4a6175", "#ced9df", "#00685b"
# The published wide cameras have fixed board bounds in top-left JPEG coordinates.
BOARDS = {
    "walk": ("Warehouse", (960, 800), (256, 63, 856, 738), 45),
    "numbers": ("Number tiles", (840, 850), (170, 274, 670, 774), 30),
}


def recording(folder, game):
    _, size, _, seconds = BOARDS[game]
    root = folder / game / "game"
    pictures = json.loads((root / "pictures.json").read_bytes())
    turns = [json.loads(line) for line in (root / "turns.jsonl").read_bytes().splitlines()]
    info = pictures[0]["info"]
    if (info["width"], info["height"]) != size or (info["fps"], info["grid_frames"]) != (20, 4):
        raise ValueError(f"Unexpected {game} camera")
    counts = {}
    presses = 0
    for frame, shot, turn in zip(range(4, 20 * seconds, 4), pictures, turns, strict=True):
        if not (shot["frame"] == turn["frame"] == frame and shot["seconds"] == turn["seconds"] == frame / 20
                and shot["image"] == turn["image_sha256"] == shot["recent"][-1][1]
                and [t for t, _ in shot["recent"]] == [i / 20 for i in range(frame - 3, frame + 1)]):
            raise ValueError(f"Inconsistent {game} picture at frame {frame}")
        if frame > 4:
            ack = turn["previous"]
            if not (ack["ok"] is True and ack["tool"] == previous["tool"]
                    and frame - 4 < ack["run_frame"] <= ack["received_frame"] <= ack["frame"] == frame
                    and not any(ack.get(k) for k in ("dropped", "replaced", "error", "notice"))):
                raise ValueError(f"Unconfirmed {game} input at frame {frame}")
            if previous["tool"] == "press_key":
                if not previous["params"].get("key"):
                    raise ValueError("Missing key name")
                presses += 1
        # The current reply has no receipt until the next packet.
        counts[frame] = presses
        previous = turn
    return root, pictures, counts


def crop(root, key, game):
    raw = (root / "pictures" / (key + ".jpg")).read_bytes()
    if sha256(raw).hexdigest() != key:
        raise ValueError("Picture digest mismatch")
    with Image.open(BytesIO(raw)) as image:
        if image.size != BOARDS[game][1]:
            raise ValueError("Picture size mismatch")
        return image.convert("RGB").crop(BOARDS[game][2])


def paired(control, trial, game):
    runs = [recording(folder, game) for folder in (control, trial)]
    first, second = [shots[0] for _, shots, _ in runs]
    if first["info"] != second["info"] or first["recent"] != second["recent"]:
        raise ValueError(f"Different opening pictures or instructions for {game}")
    for left, right in reversed(list(zip(runs[0][1], runs[1][1], strict=True))):
        if game == "walk" and left["seconds"] != 8:
            continue
        panels = []
        for (root, _, counts), shot in zip(runs, (left, right)):
            board = crop(root, shot["image"], game)
            # Avoid showing a tile partway between two squares. The HUD may keep moving.
            if game == "numbers" and any(crop(root, key, game).tobytes() != board.tobytes()
                                         for _, key in shot["recent"][:-1]):
                break
            panels.append((board, counts[shot["frame"]]))
        if len(panels) == 2:
            return first["info"]["controls"], left["seconds"], panels
    raise ValueError(f"No matching still frames for {game}")


def font(size, display=False):
    filename = "barlow-semibold.ttf" if display else "dm-sans.ttf"
    return ImageFont.truetype(str(FONTS / filename), size)


def figure(control, trial):
    image = Image.new("RGB", (1360, 1210), "white")
    draw = ImageDraw.Draw(image)
    centers = (632, 1092)
    draw.text((48, 52), "Movement instructions", INK, font(34, True), anchor="lm")
    for x, title, color in zip(centers, ("Previous player", "Revised player"), (INK, TEAL)):
        draw.text((x, 52), title, color, font(36, True), anchor="mm")
    draw.line((48, 98, 1312, 98), INK, width=3)
    draw.line((48, 672, 1312, 672), RULE, width=2)

    for game, top in (("walk", 128), ("numbers", 706)):
        text, seconds, panels = paired(control, trial, game)
        draw.text((48, top + 18), BOARDS[game][0], INK, font(44, True), anchor="lt")
        draw.text((48, top + 78), f"{seconds:.1f} seconds into play", MUTED, font(25), anchor="lt")
        if "|" in text:
            layout = "Key table"
        else:
            layout = "One key per line" if "\n" in text else "Separate sentences"
        draw.text((48, top + 152), layout, MUTED, font(26, True), anchor="lt")
        # Wrap at sentence boundaries so the key and direction stay together.
        lines = re.split(r"(?<=\.) +|\r?\n", text.strip())
        face = font(27)
        if len(lines) > 7 or any(face.getlength(line) > 344 for line in lines):
            raise ValueError("The instructions exceed the space in the figure")
        for i, line in enumerate(lines):
            draw.text((48, top + 199 + 39 * i), line, INK, face, anchor="lt")
        for x, (picture, count), color in zip(centers, panels, (MUTED, TEAL)):
            height = round(400 * picture.height / picture.width)
            image.paste(picture.resize((400, height), Image.Resampling.LANCZOS), (x - 200, top))
            label = f"{count} confirmed key press" + ("" if count == 1 else "es")
            draw.text((x, top + height + 42), label, color, font(30, True), anchor="mm")
        print(game, f"{seconds:.1f}s", [count for _, count in panels], "confirmed key presses")
    return image


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("control", "trial", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = figure(args.control, args.trial)
    with args.output.open("xb") as out:
        result.save(out, "PNG")
