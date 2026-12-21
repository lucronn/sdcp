"""Verify and show the two consecutive inputs that created the first pictured 2,048 tile."""

import argparse
import gzip
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from check import classify_move, slide
from movie import DARK, DIM, GOLD, MINT, PAPER, font, selected_images, video_writer


def winning_moves(folder):
    with gzip.open(folder / "boards.jsonl.gz", "rt") as stream:
        rows = list(map(json.loads, stream))
    arrows = [i for i, r in enumerate(rows) if r["key"]]
    for n in range(1, len(arrows) - 1):
        a, b, c = arrows[n - 1 : n + 2]
        first, second, end = (rows[i] for i in (a, b, c))
        if any(r["board"] is None for r in (first, second, end)):
            continue
        before = second["board"]
        if max(before) >= 2048 or max(end["board"]) != 2048 or before.count(1024) != 2:
            continue
        if classify_move(rows[b : c + 1])[0] != "verified":
            continue
        first_moved, gain = slide(first["board"], first["key"])
        if (
            classify_move(rows[a : b + 1])[0] != "verified"
            or gain != 1024
            or first_moved.count(1024) != 2
        ):
            continue
        assert slide(before, second["key"])[1] == 2048
        return [
            {
                "frame": r["frame"],
                "seconds": r["seconds"],
                "arrow": r["key"],
                "board": r["board"],
                "image": r["image_sha256"],
            }
            for r in (first, second, end)
        ]
    raise ValueError(
        "The pictured, acknowledged two-move winning sequence was not found."
    )


def render(archive, output):
    folder = HERE / "early"
    first, second, formed = winning_moves(folder)
    terminal = json.loads((folder / "pictured.json").read_bytes())
    banner = terminal["first_messages"]["win"]["frame"]
    score = terminal["finish"]["score"]
    a, b, c = (r["frame"] for r in (first, second, formed))
    end = banner + 18
    ticks = list(range(a - 16, end + 1))
    photos = selected_images(archive, set(ticks))
    sequence = []
    for tick in ticks:
        repeat = {a: 37, b: 38, c: 27, end: 48}.get(tick, 1)
        sequence.extend([tick] * repeat)
    with video_writer(output) as stream:
        for tick in sequence:
            page = Image.new("RGB", (1280, 720), DARK)
            paint = ImageDraw.Draw(page)
            paint.text(
                (52, 27),
                "The two moves that made 2,048",
                font=font(44, True),
                fill=PAPER,
            )
            paint.text(
                (55, 93),
                "Original animated game  •  Mac competition notebook",
                font=font(23),
                fill=DIM,
            )
            page.paste(photos[tick], (104, 152))
            if tick < b:
                head = "Two 512 tiles"
                desc = [
                    "Left joins them into 1,024.",
                    "That puts two 1,024 tiles",
                    "in the same column.",
                ]
            elif tick < c:
                head = "Two 1,024 tiles"
                desc = [
                    "Down joins them into 2,048.",
                    "The gateway acknowledged",
                    "both arrow requests.",
                ]
            elif tick < banner:
                head = "2,048"
                desc = ["The tile is visible in", "the bottom-left square."]
            else:
                head = "You win!"
                desc = [f"Final score   {score:,}", "The game printed the result."]
            paint.text((574, 216), head, font=font(51, True), fill=MINT)
            for i, line in enumerate(desc):
                paint.text((578, 317 + 46 * i), line, font=font(29), fill=PAPER)
            paint.text(
                (577, 584),
                f"{int(tick / 20) // 60}:{tick / 20 % 60:05.2f} game time",
                font=font(23),
                fill=GOLD,
            )
            stream.write(page.tobytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    proof = winning_moves(HERE / "early")
    if args.check:
        assert proof == json.loads((HERE / "winning-moves.json").read_bytes())
        assert winning_moves(HERE / "recovery") == json.loads(
            (HERE / "recovery" / "winning-moves.json").read_bytes()
        )
    if args.archive:
        if not args.output:
            p.error("Supply --output with --archive")
        render(args.archive, args.output)
    else:
        print(json.dumps(proof, indent=2))
