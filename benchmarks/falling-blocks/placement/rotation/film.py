"""Show the first different request, followed by both complete games in time lapse."""

import json
import sys
from bisect import bisect_right
from io import BytesIO
from itertools import repeat
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import contents, history

sys.path.insert(0, str(HERE.parents[2] / "growing-trail/long-games"))
from replay import encode


def render(result):
    matched = result["first_different_decisions"]["repeat"]
    frame = matched["frame"]
    if frame is None or not matched["same_current_pictures"]:
        raise ValueError(
            "The two players did not issue different inputs on a shared picture."
        )

    def panel(role, archive):
        files = contents(archive)
        game = result["games"]["repeat"][role]
        return (
            files,
            history(files),
            {r["frame"]: r for r in map(json.loads, files["turns.jsonl"].splitlines())},
            [clear["frame"] for clear in game["clears"] for _ in clear["rows"]],
            game["game_over"],
        )

    players = [
        panel("previous", HERE.parent / "endurance/trial-long.tar.xz"),
        panel("rotation", HERE / "repeat-rotation.tar.xz"),
    ]
    box = (286, 46, 610, 690)
    size = (696, 784)
    font = ImageFont.load_default(size=19)
    heading = ImageFont.load_default(size=27)
    small = ImageFont.load_default(size=16)
    keys = {
        "ArrowLeft": "Left",
        "ArrowRight": "Right",
        "ArrowDown": "Drop faster",
        "ArrowUp": "Rotate",
        None: "Wait",
    }

    def picture(tick, closeup):
        out = Image.new("RGB", size, "#182027")
        pen = ImageDraw.Draw(out)
        title = (
            "First different request" if closeup else "Ten minutes on the same board"
        )
        pen.text((16, 9), title, font=heading, fill="white")
        minute, second = divmod(tick / 20, 60)
        pen.text(
            (680, 15),
            f"{int(minute)}:{second:05.2f}",
            anchor="ra",
            font=font,
            fill="white",
        )
        for (files, pictures, turns, clears, loss), x, label in zip(
            players, (16, 356), ("Previous player", "Wait for rotation"), strict=True
        ):
            key = pictures[tick]
            with Image.open(BytesIO(files["pictures/" + key + ".jpg"])) as img:
                out.paste(img.crop(box), (x, 71))
            pen.text((x, 45), label, font=font, fill="white")
            if closeup:
                decision = turns[tick - tick % 4]
                caption = "Request   " + keys[decision["key"]]
            else:
                rows = bisect_right(clears, tick)
                caption = f"{rows} row" + ("" if rows == 1 else "s")
                if loss and tick >= loss["frame"]:
                    caption += "   ·   Game over"
            pen.text((x, 723), caption, font=font, fill="#ffdc89")
        legend = (
            "0.2× speed · Each label shows the issued request"
            if closeup
            else "30× speed · Rows counted from the recorded game pictures"
        )
        pen.text((16, 755), legend, font=small, fill="#d1dfe1")
        return out

    def frames():
        for tick in range(frame - 8, frame + 25):
            yield from repeat(picture(tick, True), 5)
        start = max(min(p[1]) for p in players)
        end = min(max(p[1]) for p in players)
        for tick in range(start, end, 30):
            yield picture(tick, False)
        yield from repeat(picture(end, False), 55)

    encode(HERE / "rotation-replay.mp4", frames(), size=size)


if __name__ == "__main__":
    render(json.loads((HERE / "results.json").read_text()))
