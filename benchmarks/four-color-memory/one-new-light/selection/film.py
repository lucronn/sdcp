"""Show two independently authored boards and only the pad clicks acknowledged by the organizer."""

import argparse
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import read, read_game

PAPER, INK, MUTED, GREEN = "#f5f1e9", "#1d2c30", "#526163", "#275b4d"
WIDTH, HEIGHT = 1160, 762
FRAME_WIDTH, FRAME_HEIGHT = 519, 414
FONTS = HERE.parents[3] / "site/fonts"


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


@lru_cache(maxsize=100)
def camera_image(path):
    with Image.open(path) as image:
        # Preserve the entire native camera and map subsequent overlays through the same scale.
        native_w, native_h = image.size
        ratio = min(FRAME_WIDTH / native_w, FRAME_HEIGHT / native_h)
        size = round(native_w * ratio), round(native_h * ratio)
        return image.resize(size, Image.Resampling.LANCZOS), native_w, native_h


class Board:
    def __init__(self, root, case, result):
        self.folder = root / f"{case}-trial"
        frames, _, _ = read_game(self.folder)
        self.camera = dict(frames)
        self.result = result
        self.round = result["rounds"][3]
        assert (
            self.round["level"] == 4
            and self.round["advanced"]
            and self.round["matched"]
        )
        (self.cue,) = self.round["new_cue"]
        self.advance = result["headings"][5]["first"]
        self.start = self.cue["first"] - 7
        self.end = self.advance + 4

    def paint(self, canvas, x, tick, *, closing):
        draw = ImageDraw.Draw(canvas)
        picture, width, height = camera_image(
            self.folder / "pictures" / (self.camera[tick] + ".jpg")
        )
        left, top = (
            x + (FRAME_WIDTH - picture.width) // 2,
            176 + (FRAME_HEIGHT - picture.height) // 2,
        )
        canvas.paste(picture, (left, top))
        draw.text((x, 603), f"Game clock  {tick / 20:.2f} s", font=font(18), fill=MUTED)
        if closing:
            count = self.result["completed"]
            draw.text(
                (x, 649), f"{count} rounds completed", font=font(26, True), fill=GREEN
            )
            return
        clicks = [c for c in self.round["clicks"] if c["applied"] <= tick]
        if clicks and tick - clicks[-1]["applied"] <= 5:
            pt = clicks[-1]["point"]
            px = left + pt["x"] * picture.width / width
            py = top + pt["y"] * picture.height / height
            draw.ellipse((px - 10, py - 10, px + 10, py + 10), outline=INK, width=3)
            draw.ellipse((px - 7, py - 7, px + 7, py + 7), outline="white", width=2)
        status = f"{len(clicks)} of 4 clicks accepted"
        if tick < self.cue["first"]:
            status = "Waiting for the new flash"
        elif tick <= self.cue["last"]:
            status = f"New flash  ·  {self.cue['pad']}"
        elif tick >= self.advance:
            status = "4 of 4  ·  Level 5 appeared"
        draw.text((x, 641), status, font=font(23, True), fill=INK)
        if clicks:
            # Print only the observed clicks, in order. Each miniature board marks the pad that was clicked.
            for i, click in enumerate(clicks):
                px = x + 107 * i
                for j, pad in enumerate(
                    ("top left", "top right", "bottom left", "bottom right")
                ):
                    lx, ty = px + (j % 2) * 15, 685 + (j // 2) * 15
                    draw.rectangle(
                        (lx, ty, lx + 12, ty + 12),
                        fill=GREEN if pad == click["pad"] else "#d1d8d4",
                    )
                draw.text((px + 35, 684), str(i + 1), font=font(20), fill=MUTED)


def render(records, report, output):
    cases = ("fresh", "transfer")
    boards = [Board(records, case, report[case]["trial"]) for case in cases]
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "19",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]

    def frame(ticks, closing=False):
        canvas = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
        draw = ImageDraw.Draw(canvas)
        draw.text((40, 17), "One flash, four clicks", font=font(42, True), fill=INK)
        draw.text(
            (40, 79),
            "Each game shows one new pad. The same player must repeat all four.",
            font=font(24),
            fill=MUTED,
        )
        for board, x, label, tick in zip(
            boards, (40, 600), ("GgauravJ05’s board", "Rohinsai4529’s board"), ticks
        ):
            draw.text((x, 132), label, font=font(25, True), fill=INK)
            board.paint(canvas, x, tick, closing=closing)
        caption = (
            "Final delivered camera frame"
            if closing
            else "Ubuntu camera recordings aligned on the fourth cue, at half speed"
        )
        draw.text((40, 728), caption, font=font(16), fill=MUTED)
        return canvas.tobytes()

    with subprocess.Popen(command, stdin=subprocess.PIPE) as out:
        try:
            first = frame([b.start for b in boards])
            for _ in range(25):
                out.stdin.write(first)
            for delta in range(max(b.end - b.start for b in boards) + 1):
                data = frame([min(b.start + delta, b.end) for b in boards])
                out.stdin.write(data)
                out.stdin.write(data)
            final = frame([596, 596], closing=True)
            for _ in range(50):
                out.stdin.write(final)
        finally:
            out.stdin.close()
        if out.wait():
            raise RuntimeError("FFmpeg could not finish the comparison.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.records, read(HERE / "qualification.json")["linux_games"], args.output)
