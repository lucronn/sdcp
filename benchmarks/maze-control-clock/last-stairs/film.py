"""Show both original game cameras through their final maze decisions."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from measure import camera_file, rows_by_frame

FONTS = Path(__file__).resolve().parents[3] / "site/fonts"
INK, DIM, GREEN, GOLD = "#edf2f3", "#b9c7cd", "#8de4ba", "#ffd178"


@lru_cache(maxsize=16)
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def closeup(path):
    from agent import dungeon_scene
    raw = path.read_bytes()
    cells, _ = dungeon_scene(raw)
    with Image.open(path) as jpeg:
        photo = jpeg.convert("RGB")
    if cells.count("@") != 1 or cells.count(">") != 1:
        return photo.resize((598, 374), Image.Resampling.LANCZOS)
    cell = min(photo.height / 22, photo.width / 30)
    left = (photo.width - cell * 30) / 2
    top = (photo.height - cell * 20) / 2
    def point(symbol):
        row, col = divmod(cells.index(symbol), 30)
        return (left + (col + .5) * cell, top + (row + .5) * cell)
    player, exit_tile = point("@"), point(">")
    # Keep a fixed 16:10 camera around the two pictured tiles with room to see the route.
    width = min(photo.width, max(740, abs(player[0] - exit_tile[0]) + 170,
                                 (abs(player[1] - exit_tile[1]) + 160) * 1.6))
    height = width / 1.6
    x = max(0, min(photo.width - width, (player[0] + exit_tile[0] - width) / 2))
    y = max(0, min(photo.height - height, (player[1] + exit_tile[1] - height) / 2))
    d = ImageDraw.Draw(photo)
    for (cx, cy), color in ((player, GOLD), (exit_tile, GREEN)):
        radius = cell * .52
        d.rounded_rectangle((cx-radius, cy-radius, cx+radius, cy+radius), radius=5, outline=color, width=3)
    return photo.crop((round(x),round(y),round(x+width),round(y+height))).resize((598,374), Image.Resampling.LANCZOS)


def render(before, after, output, partial=None):
    records = [json.loads((p / "practice.json").read_bytes()) for p in (before, after)]
    seconds = records[0]["minutes"] * 60
    if partial is None:
        dates = [r["opening_layout"]["pictured_date"] for r in records]
    else:
        dates = [partial["settled_first_floor"][role]["date"] for role in ("released","trial")]
        if any(r["wall_capped_s"] is None for r in records) or partial["valid_comparison"]:
            raise ValueError("A partial film needs two recorded wall caps")
    date = dates[0]
    if dates[1] != date or any(r["minutes"] * 60 != seconds for r in records):
        raise ValueError("The two players received different dates or time limits")
    rows = [rows_by_frame(p) for p in (before, after)]
    frames = sorted(set(rows[0]) & set(rows[1]))
    difference = next((f for f in frames if (rows[0][f]["tool"], rows[0][f]["params"]) !=
                       (rows[1][f]["tool"], rows[1][f]["params"])), None)
    final_frame = int(seconds * 20)
    end = final_frame - 4
    if partial is not None:
        end = frames[-1]
        for role in ("released","trial"):
            if partial["last_shared_camera"][role]["frame"] != end:
                raise ValueError("The last shared picture differs from the checked measurement")
    frames = [f for f in frames if f >= end - 108]
    if not frames or frames[-1] != end:
        raise ValueError("Both cameras must reach the selected final decision")
    encoder = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","10",
               "-i","-","-an","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p",
               "-movflags","+faststart",str(output)]
    with subprocess.Popen(encoder, stdin=subprocess.PIPE) as stream:
        for frame in frames:
            canvas = Image.new("RGB",(1280,720),"#101b24")
            d = ImageDraw.Draw(canvas)
            title = "The maze before the wall-time cutoff" if partial else "The last five seconds of the maze"
            d.text((28,16),title,font=font(43,True),fill=INK)
            d.text((1251,33),f"{(final_frame-frame)/20:.1f} s left",font=font(28,True),fill=INK,anchor="ra")
            d.text((28,82),f"{date} practice maze",font=font(21),fill=DIM)
            d.text((1251,84),"Gold = player     Green = stairs",font=font(19),fill=DIM,anchor="ra")
            for i,(folder,title) in enumerate(((before,"Released player"),(after,"Clock-aware player"))):
                x = 28 + 626*i
                row = rows[i][frame]
                d.text((x,128),title,font=font(26,True),fill=INK)
                image = closeup(camera_file(folder,row["image_sha256"]))
                canvas.paste(image,(x,173))
                hud = row.get("hud") or {}
                if all(k in hud for k in ("floor","nutrients","score")):
                    d.text((x,563),f"Floor {hud['floor']}   ×   {hud['nutrients']} nutrients",font=font(23),fill=DIM)
                    d.text((x,601),f"{hud['score']:,} points",font=font(36,True),fill=GREEN)
                key = row.get("key")
                action = key.removeprefix("Arrow") if key else "Wait"
                d.text((x+596,600),action,font=font(27),fill=GOLD,anchor="ra")
            if frame == difference:
                d.text((28,667),"First different move",font=font(24,True),fill=INK)
            elif frame == frames[-1]:
                previous = frame - 4
                changed_score = any((arm[frame].get("hud") or {}).get("score") !=
                                    (arm.get(previous, {}).get("hud") or {}).get("score") for arm in rows)
                caption = ("Last decision. A new score needs a second picture to count."
                           if changed_score else "Last decision before time expired")
                if partial is not None:
                    caption = f"Last shared picture at {end/20:.1f} of {seconds:g} game seconds"
                d.text((28,667),caption,font=font(24),fill=INK)
            repeats = 22 if frame == difference or frame == frames[-1] else 3
            pixels = canvas.tobytes()
            for _ in range(repeats):
                stream.stdin.write(pixels)
        stream.stdin.close()
        if stream.wait():
            raise RuntimeError("Could not encode the maze replay")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "before", "after", "output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--partial-result", type=Path)
    args = cli.parse_args()
    sys.path.insert(0,str(args.source.resolve()))
    partial = json.loads(args.partial_result.read_bytes()) if args.partial_result else None
    render(args.before,args.after,args.output,partial)
