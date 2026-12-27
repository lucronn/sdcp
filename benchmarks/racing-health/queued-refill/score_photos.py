"""Render the matched pictures at the first gain, first reversal, last reversal and finish."""
from hashlib import sha256
from pathlib import Path
import json
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2]/"site/fonts"


def render(root, source, kit, output):
    sys.path[:0] = [str(source), str(kit)]
    from agent import track_image
    from race_score import read_race_score, read_racing_line

    intervals = json.loads((HERE/"full/stripe-difference.json").read_bytes())["intervals"]
    ticks = [intervals[0]["first"] + 1, intervals[1]["first"] + 2, intervals[-1]["first"] + 2, 11996]
    canvas = Image.new("RGB", (1200, 824), "#f7f5ee")
    draw = ImageDraw.Draw(canvas)
    def label(x, y, text, size=20, bold=False):
        face = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
        draw.text((x, y), text, font=ImageFont.truetype(str(FONTS/face), size), fill="#172a2a")

    label(28, 18, "Ten minutes on the same road", 36, True)
    label(30, 74, "Green earns points. Purple means the car is off the stripe.", 21)
    subtitles = ("First gain", "First reversal", "Last reversal", "Last picture")
    report = {}
    for i, (frame, text) in enumerate(zip(ticks, subtitles)):
        label(30+291*i, 120, f"{text}   {frame/20:.2f} s", 19, True)
    for j, role in enumerate(("selected", "trial")):
        folder = root/role/"off_line"
        pictures = json.loads((folder/"pictures.json").read_bytes())
        keys = {round(seconds*20): key for item in pictures for seconds,key in item["recent"]}
        report[role] = []
        for i, frame in enumerate(ticks):
            key = keys[frame]
            data = (folder/"pictures"/(key+".jpg")).read_bytes()
            assert sha256(data).hexdigest() == key
            board = track_image(data)
            screen,score = read_race_score(board)
            assert screen == "racing"
            stripe = read_racing_line(board)
            report[role].append({"frame":frame, "jpeg":key, "points":score, "stripe":stripe})
            x, y = 30 + 291*i, 160 + j*330
            canvas.paste(board, (x, y))
            title = "Release" if role == "selected" else "Revision"
            detail = f"{score:,} points" if i == 3 else stripe
            label(x, y + 267, f"{title}   ·   {detail}", 20, True)
    canvas.save(output)
    return report


if __name__ == "__main__":
    print(json.dumps(render(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
