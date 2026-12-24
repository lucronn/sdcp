"""Render the deciding seconds of a completed practice pair from its original decision JPEGs."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import closeup, font, INK, DIM, GOLD, GREEN
from measure import rows_by_frame


def render(games, photos, measurement, output):
    from agent import dungeon_scene

    record = json.loads(measurement.read_bytes())
    compare = record["comparison"]
    assert record["valid_comparison"] and record["board"] == "october"
    assert compare["first_different_control"]["frame"] == 2308
    paths = [games / ("october-" + name) for name in ("released", "trial")]
    rows = [rows_by_frame(folder) for folder in paths]
    labels = ("Current contest player", "Stair-first experiment")
    scores = [compare[name]["best"]["score"] for name in ("release", "trial")]
    assert scores == [300, 285]

    @lru_cache(maxsize=96)
    def shot(key, folder):
        picture = photos / folder / (key + ".jpg")
        raw = picture.read_bytes()
        assert sha256(raw).hexdigest() == key
        return closeup(picture), dungeon_scene(raw)[1]

    # Hold the first different decision so viewers can see both possible moves.
    sequence = [(2304, 28), (2308, 40)]
    sequence.extend((frame, 7) for frame in range(2312, 2396, 4))
    sequence.append((2396, 42))
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
               "1280x720", "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2",
               "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", output]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as stream:
        for frame, hold in sequence:
            canvas = Image.new("RGB", (1280, 720), "#101b24")
            d = ImageDraw.Draw(canvas)
            d.text((28, 15), "There was time for one more flower", font=font(40, True), fill=INK)
            d.text((1252, 30), f"{frame/20:.1f} / 120 s", font=font(25, True), fill=INK, anchor="ra")
            d.text((28, 78), "Blarglike  /  October 19, 2027 practice board", font=font(21), fill=DIM)
            for i, (folder, turns) in enumerate(zip(paths, rows)):
                x = 28 + 626 * i
                row = turns[frame]
                image, hud = shot(row["image_sha256"], folder.name)
                d.text((x, 130), labels[i], font=font(26, True), fill=INK)
                canvas.paste(image, (x, 173))
                if hud.get("score") is not None:
                    d.text((x, 557), f"Floor {hud['floor']}  ×  {hud['nutrients']} nutrients",
                           font=font(22), fill=DIM)
                    d.text((x, 591), f"{hud['score']} points", font=font(34, True), fill=GREEN)
                elif frame == 2396:
                    d.text((x, 557), "Highest confirmed score", font=font(22), fill=DIM)
                    d.text((x, 591), f"{scores[i]} points", font=font(34, True), fill=GREEN)
                arrow = (row.get("key") or "Wait").removeprefix("Arrow")
                d.text((x+596, 600), arrow, font=font(24), fill=GOLD, anchor="ra")
            if frame < 2308:
                caption = "Both players have 266 points. A flower and the stairs are in view."
            elif frame == 2308:
                caption = "First different move. The current player turns left. The experiment takes the stairs."
            elif frame < 2324:
                caption = "The stair player climbs first with 19 nutrients."
            elif frame < 2340:
                caption = "The current player picks up one flower. It now has 20 nutrients."
            else:
                caption = "Both reach floor 15. One extra flower is worth 15 points."
            d.text((28, 665), caption, font=font(23), fill=INK)
            pixels = canvas.tobytes()
            for _ in range(hold):
                stream.stdin.write(pixels)
        stream.stdin.close()
        if stream.wait():
            raise RuntimeError("The replay encoder failed")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("source", "games", "photos", "measurement", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    sys.path.insert(0, str(a.source.resolve()))
    render(a.games, a.photos, a.measurement, a.output)
