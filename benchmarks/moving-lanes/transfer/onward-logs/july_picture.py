"""Annotate two original July pictures with the frog and the last visible onward landing."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


def draw_picture(game, source, output):
    sys.path.insert(0, str(source.resolve()))
    from moving_lanes import half_image, PaintedCourt, lanes_before_move, painted_shift
    frames = json.loads((game / "pictures.json").read_bytes())
    def data(key):
        raw = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw
    first = frames[0]
    court = PaintedCourt.calibrate(half_image(data(first["recent"][0][1])), half_image(data(first["image"])))
    fonts = Path(__file__).resolve().parents[4] / "site/fonts"
    bold = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 28)
    small = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 22)
    page = Image.new("RGB", (912, 578), "#131c22")
    pen = ImageDraw.Draw(page)
    cyan, gold = "#85e6f2", "#ffdc72"
    pen.text((28, 16), "The frog and its next landing window", font=bold, fill="#f7f8f9")
    pen.text((28, 61), "Frog", fill=cyan, font=small)
    pen.text((117, 61), "Overlap between the two right-moving rows", fill=gold, font=small)
    for seconds, y, caption in [(40.0, 103, "40.0 s    The frog enters the river."),
                                (43.6, 334, "43.6 s    The last overlap reaches the right edge.")]:
        packet, = (p for p in frames if p["seconds"] == seconds)
        snapshot = data(packet["image"])
        rgb = half_image(snapshot)
        board = court.read(rgb)
        old_t, old_key = packet["recent"][0]
        lanes = lanes_before_move(court.read(half_image(data(old_key))), board, seconds-old_t, painted_shift)
        high, low = board.divider-3, board.divider-2
        intervals = [(max(a,c), min(b,e)) for a,b in lanes[low].spans for c,e in lanes[high].spans
                     if min(b,e)-max(a,c) >= board.pitch*.30]
        assert len(intervals) == 1
        with Image.open(BytesIO(snapshot)) as original:
            scale = original.width / rgb.shape[1]
            img = original.convert("RGB")
        x0, y0, x1, _ = court.bounds
        x = lambda pos: round((x0+pos)*scale)
        y_from_top = lambda pos: round((y0+pos)*scale)
        box = ImageDraw.Draw(img)
        left, right = intervals[0]
        box.rectangle((x(left), y_from_top(court.ys[high]-.46*board.pitch),
                       x(right)-1, y_from_top(court.ys[low]+.46*board.pitch)), outline=gold, width=4)
        frog_y = court.ys[board.row]
        radius = .47*board.pitch
        box.ellipse((x(board.x-radius), y_from_top(frog_y-radius), x(board.x+radius),
                     y_from_top(frog_y+radius)), outline=cyan, width=4)
        crop = img.crop((x(0), y_from_top(court.ys[high]-.60*board.pitch), round(x1*scale),
                         y_from_top(court.ys[board.divider-1]+.60*board.pitch)))
        pen.text((28, y), caption, font=small, fill="#f7f8f9")
        page.paste(crop, (28, y+39))
    page.save(output, quality=92, optimize=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("game", "source", "output"):
        cli.add_argument(key, type=Path)
    draw_picture(**vars(cli.parse_args()))
