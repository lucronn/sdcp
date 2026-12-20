"""Show the recorded 21-second wait beside the new player's first game on that board."""

from io import BytesIO
from itertools import repeat
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from check_games import contents, history

sys.path.insert(0, str(HERE.parents[3] / "growing-trail/long-games"))
from replay import encode


def render():
    proof = json.loads((HERE / "mac-recovery.json").read_bytes())
    assert proof["confirmed"]
    stall = json.loads((HERE / "stall.json").read_bytes())
    first, last = stall["first_skip"], stall["last_skip"]
    controls = {
        "ArrowUp": "Rotate",
        "ArrowLeft": "Left",
        "ArrowRight": "Right",
        "ArrowDown": "Down",
    }
    players = []
    for f in (
        HERE.parent / "confirmed/mac-candidate.tar.xz",
        HERE / "mac-candidate.tar.xz",
    ):
        files = contents(f)
        ts = history(files)
        moves = {
            t["frame"]: t for t in map(json.loads, files["turns.jsonl"].splitlines())
        }
        players.append((files, ts, moves))
    size = (704, 802)
    head = ImageFont.load_default(size=25)
    face = ImageFont.load_default(size=18)
    small = ImageFont.load_default(size=16)

    def panel(tick):
        im = Image.new("RGB", size, "#172328")
        d = ImageDraw.Draw(im)
        d.text(
            (18, 10), "Finding the falling piece again", font=head, fill="white"
        )
        d.text((686, 15), f"{tick/20:.1f} s", font=small, anchor="ra", fill="white")
        for x, (files, ts, moves), title in zip(
            (20, 363), players, ("Previous reader", "Updated reader"), strict=True
        ):
            d.text((x, 50), title, font=face, fill="#e8efeb")
            with Image.open(BytesIO(files["pictures/" + ts[tick] + ".jpg"])) as board:
                im.paste(board.crop((262, 38, 586, 682)), (x, 84))
            req = moves[(tick // 4) * 4]
            move = (
                "Wait"
                if req["tool"] == "skip"
                else "Two taps" if req["tool"] == "sequence" else controls[req["key"]]
            )
            d.text((x, 737), "Requested: " + move, font=face, fill="#fcd280")
        d.text(
            (20, 774),
            "2× game speed   ·   Same game and pictured opening",
            font=small,
            fill="#cfdddf",
        )
        return im

    def frames():
        yield from repeat(panel(first - 4), 25)
        for t in range(first - 4, last + 9, 2):
            yield panel(t)
        yield from repeat(panel(last + 8), 35)

    encode(HERE / "recovery.mp4", frames(), size=size)


if __name__ == "__main__":
    render()
