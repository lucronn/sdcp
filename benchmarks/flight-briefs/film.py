"""Show the complete first Mac pair and the complete second Linux pair on the game clock."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
WHITE, MUTED, ACCENT = "#edf4fa", "#a9bdce", "#9ed8c1"


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def recording(folder):
    packets = json.loads((folder / "pictures.json").read_bytes())
    rows = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    frames = [(seconds, key) for packet in packets for seconds, key in packet["recent"]]
    assert len(frames) == 596 and all(t == i / 20 for i, (t, _) in enumerate(frames, 1))
    return frames, {row["frame"]: row.get("cash") for row in rows}


def render(root, output):
    result = json.loads((HERE / "results.json").read_bytes())["runs"]
    background = "#111e2b"
    size = (1440, 670)

    @lru_cache(maxsize=16)
    def picture(key):
        with Image.open(root / "pictures" / (key + ".jpg")) as game:
            return ImageOps.contain(game.convert("RGB"), (682, 425), Image.Resampling.LANCZOS)

    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", "1440x670", "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-preset",
            "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as pipe:
        for case, name in (("A", "First wording  /  Mac"), ("linux-B", "Second wording  /  Linux")):
            streams = [recording(root / (case + suffix)) for suffix in ("-release", "-trial")]
            base = Image.new("RGB", size, background)
            static = ImageDraw.Draw(base)
            static.text((32, 18), "Can it still fly when the instructions change?", fill=WHITE, font=font(42, True))
            static.text((33, 83), "Both notebooks got the same game, seed and rewritten instructions.",
                        fill=MUTED, font=font(23))
            static.text((32, 153), "Previous notebook", fill=WHITE, font=font(28, True))
            static.text((734, 153), "Revised notebook", fill=ACCENT, font=font(28, True))
            static.text((34, 619), name, fill=MUTED, font=font(23))
            for tick in range(1, 597):
                frame = base.copy()
                pen = ImageDraw.Draw(frame)
                for x, (images, cash) in zip((32, 734), streams, strict=True):
                    _, key = images[tick - 1]
                    game = picture(key)
                    frame.paste(game, (x, 196))
                    balance = cash.get(tick - tick % 4)
                    if balance is not None:
                        pen.text((x + 675, 153), f"${balance:,}", anchor="ra", fill=WHITE, font=font(28, True))
                pen.text((1407, 619), f"{tick / 20:04.1f} game seconds", anchor="ra", fill=MUTED, font=font(23))
                pipe.stdin.write(frame.tobytes())
        card = Image.new("RGB", size, background)
        pen = ImageDraw.Draw(card)
        pen.text((80, 62), "Game dollars earned in 30 seconds", font=font(51, True), fill=WHITE)
        for x, label in ((900, "Previous"), (1335, "Revised")):
            pen.text((x, 190), label, font=font(28), fill=MUTED, anchor="ra")
        for row, (case, label) in enumerate((("A", "First wording  /  Mac"), ("B", "Second wording  /  Mac"),
                                            ("linux-B", "Second wording  /  Linux"))):
            y = 264 + row * 85
            pen.text((82, y), label, font=font(35), fill=WHITE)
            for x, kind in ((900, "-release"), (1335, "-trial")):
                score = result[case + kind]
                value = score["dollars"]
                label = f"${value:,}" if value is not None else (
                    "On the menu" if score["all_menu_picture_count"] == 596 else "Unread")
                pen.text((x, y), label, font=font(39, True), fill=WHITE if kind == "-release" else ACCENT, anchor="ra")
        pen.text((82, 575), "Local practice earnings read from the game's own display.", font=font(24), fill=MUTED)
        raw = card.tobytes()
        for _ in range(80):
            pipe.stdin.write(raw)
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("FFmpeg failed to encode the flight comparison")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    render(a.evidence, a.output)
