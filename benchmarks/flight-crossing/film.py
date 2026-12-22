"""Cut the three synchronized comparisons from the archived organizer cameras."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[1] / "site/fonts"
INK, DIM, GREEN, BG = "#eff4f3", "#b8c8d0", "#9ce6c3", "#101d28"
SIZE = (1440, 678)


@lru_cache
def font(size, bold=False):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(FONT / name), size)


def camera(folder):
    packets = json.loads((folder / "pictures.json").read_bytes())
    rows = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    return ({round(t * 20): key for p in packets for t, key in p["recent"]},
            {r["frame"]: r for r in rows})


def render(root, output):
    result = json.loads((HERE / "results.json").read_bytes())
    crops = (230, 52, 1130, 592)

    @lru_cache(maxsize=12)
    def game_image(key, zoom):
        with Image.open(root / "pictures" / (key + ".jpg")) as game:
            if zoom:
                return game.crop(crops).resize((678, 407), Image.Resampling.LANCZOS)
            return game.resize((672, 420), Image.Resampling.LANCZOS)

    encode = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
              "-s", "1440x678", "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast",
              "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(encode, stdin=subprocess.PIPE) as pipe:
        for case in ("calibration", "A", "B"):
            zoom = case == "calibration"
            suffix = "-detour" if zoom else "-trial"
            streams = [camera(root / (case + role)) for role in ("-release", suffix)]
            if zoom:
                start, length = 457, 140
                caption = "The green ship approaches a white shield. Blue streaks cross its path."
                footer = "Known course  /  enlarged  /  half speed"
            else:
                pair = result["pairs"][case]
                first = pair["first_different_request"]
                start = min(997, max(1, round((first or 50.8) * 20) - 20))
                length = 200
                if first is None:
                    caption = "Both pilots issued the same controls for the full minute."
                elif pair["first_different_picture"] is None:
                    caption = f"The controls differed at {first:.1f} seconds. All 1,196 game pictures matched."
                else:
                    caption = f"Both pilots saw the same opening. Their first different request came at {first:.1f} seconds."
                footer = f"Fresh course {case}  /  full view  /  game speed"
            base = Image.new("RGB", SIZE, BG)
            pen = ImageDraw.Draw(base)
            pen.text((32, 16), "Is the shield worth the trip?", font=font(45, True), fill=INK)
            pen.text((33, 80), caption, font=font(24), fill=DIM)
            for x, label, color in ((32, "Released pilot", INK), (736, "Trial pilot", GREEN)):
                pen.text((x, 142), label, fill=color, font=font(30, True))
            pen.text((32, 620), footer, font=font(23), fill=DIM)
            for tick in range(start, start + length):
                shot = base.copy()
                pen = ImageDraw.Draw(shot)
                for x, (frames, rows) in zip((32, 736), streams, strict=True):
                    picture = game_image(frames[tick], zoom)
                    shot.paste(picture, (x, 195))
                    row = rows.get(tick - tick % 4, {})
                    if isinstance(row.get("ships"), int):
                        pen.text((x + 672, 145), f"{row['ships']} ships", anchor="ra", fill=INK, font=font(25))
                pen.text((1408, 620), f"{tick / 20:04.1f} game seconds", anchor="ra", font=font(23), fill=DIM)
                raw = shot.tobytes()
                pipe.stdin.write(raw)
                if zoom:
                    pipe.stdin.write(raw)
        card = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(card)
        pen.text((54, 35), "Confirmed earnings and ships remaining", font=font(48, True), fill=INK)
        pen.text((56, 110), "One minute per flight. The cash reader checks the display every 0.2 seconds.",
                 font=font(25), fill=DIM)
        for x, word in ((905, "Released"), (1370, "Trial")):
            pen.text((x, 192), word, anchor="ra", font=font(29, True), fill=DIM)
        for i, (key, label) in enumerate((("A", "Course A  /  Mac"), ("B", "Course B  /  Mac"),
                                          ("linux-B", "Course B  /  Linux"))):
            pair = result["pairs"][key]
            y = 270 + i * 96
            pen.text((56, y), label, font=font(35, True), fill=INK)
            for role, x, color in (("release", 905, INK), ("trial", 1370, GREEN)):
                score = pair[role]
                value = f"${score['cash']:,}   ·   {score['lives_at_end']} ships"
                pen.text((x, y), value, anchor="ra", font=font(35, True), fill=color)
        pen.text((56, 572), "Mac B reached $910 in the last two pictures. The scoring rule confirmed $870.",
                 font=font(25), fill=DIM)
        pen.text((56, 618), "The organizer recorded zero for every flight.", font=font(23), fill=DIM)
        raw = card.tobytes()
        for _ in range(110):
            pipe.stdin.write(raw)
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("FFmpeg failed to encode the crossing comparison")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.evidence, args.output)
