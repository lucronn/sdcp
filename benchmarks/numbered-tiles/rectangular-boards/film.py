"""Render the original side-by-side cameras with independently confirmed move counts."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
STYLE = run_path(str(HERE.parent / "arrow-direction/film.py"))
FONT = STYLE["font"]
PAPER, INK, DIM, GREEN = (STYLE[k] for k in ("PAPER", "INK", "DIM", "GREEN"))
W, H, FPS = 1080, 660, 20


def read(p):
    return json.loads(p.read_bytes())


@lru_cache(maxsize=160)
def board_crop(path, cols, rows):
    if sha256(path.read_bytes()).hexdigest() != path.stem:
        raise ValueError("Movie source picture differs from the game camera")
    x, y = 420 - 24*cols, 197
    with Image.open(path) as image:
        crop = image.convert("RGB").crop((x-4, y-4, x+48*cols+4, y+48*rows+4))
    scale = min(390/crop.width, 298/crop.height)
    return crop.resize((round(crop.width*scale), round(crop.height*scale)), Image.Resampling.LANCZOS)


def film(live, reports, destination):
    destination.parent.mkdir(exist_ok=True, parents=True)
    title, label, body, small = FONT(43, True), FONT(30, True), FONT(25), FONT(22)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
               "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination)]
    chapters = []
    frames = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as video:
        for case, headline, caption in (
                ("portrait", "One more row", "The same 12 spaces. Both players get the same keyboard instructions."),
                ("landscape", "Now turn the board sideways", "Here an arrow moves the empty space. The instructions are identical.")):
            report = read(reports/case/"result.json")
            cols, rows = report["columns"], report["rows"]
            views = []
            for role in ("selected", "trial"):
                game = live/f"{case}-{role}"/"game"
                imgs = {round(t*20): game/"pictures"/(key+".jpg") for obs in read(game/"pictures.json") for t,key in obs["recent"]}
                moves = [m["frame"] for m in read(reports/case/(role+"-swaps.json"))]
                views.append((imgs, moves, report["runs"][role]["won_s"]))
            end = round(20*(views[1][2] or (report["seconds"]-.2)))
            timeline = [1]*12 + list(range(1,end+1,2)) + [end]*26
            chapters.append(dict(case=case, start_s=frames/FPS, through_game_s=end/20))
            for tick in timeline:
                picture = Image.new("RGB", (W,H), PAPER)
                draw = ImageDraw.Draw(picture)
                draw.text((42,24), headline, font=title, fill=INK)
                draw.text((44,86), caption, font=body, fill=DIM)
                draw.line((44,135,1035,135), fill="#bac8bf", width=2)
                for center, name, (images, moves, won) in zip((273,800), ("Selected notebook","Rectangular-board trial"), views):
                    draw.text((center,170), name, font=label, fill=INK, anchor="mt")
                    frame = max(t for t in images if t<=tick)
                    crop = board_crop(images[frame], cols, rows)
                    picture.paste(crop,(center-crop.width//2,368-crop.height//2))
                    count = bisect_right(moves,tick)
                    draw.text((center,532), f"{count} verified moves", anchor="mt", font=body, fill=DIM)
                    if won is not None and tick >= round(won*20):
                        draw.text((center,574), f"Solved in {won:.1f} s", anchor="mt", font=label, fill=GREEN)
                draw.text((44,626), f"{cols} columns × {rows} rows     ·     Game clock  {tick/20:.2f} s     ·     Playback  2×",
                          font=small, fill=DIM)
                video.stdin.write(picture.tobytes())
                frames += 1
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Video encoding failed")
    return dict(sha256=sha256(destination.read_bytes()).hexdigest(), width=W, height=H, frames=frames,
                seconds=frames/FPS, chapters=chapters)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("live", "reports", "destination", "receipt"):
        p.add_argument(name,type=Path)
    a = p.parse_args()
    a.receipt.write_text(json.dumps(film(a.live, a.reports, a.destination), indent=2)+"\n")
