"""Present the two October cameras on a shared game clock around the end of the first flight."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import Camera, font


def build(games, movie):
    row = json.loads((HERE / "results.json").read_bytes())["courses"]["B"]
    roles = ("released", "trial")
    cameras = [Camera(games / ("B-" + role)) for role in roles]
    counts = [
        {p["after"]["frame"]: p["attempt"] for p in row[role]["passages"]}
        for role in roles
    ]
    end = row["released"]["endings"][0]["frame"]
    req = next(iter(row["requests"]), None)
    with subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1280x768",
            "-r",
            "20",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            movie,
        ],
        stdin=subprocess.PIPE,
    ) as encoder:
        written = 0

        def scene(tick, heading, sub, hold=1):
            nonlocal written
            image = Image.new("RGB", (1280, 768), "#11222a")
            pen = ImageDraw.Draw(image)
            pen.text((42, 19), heading, font=font(41, True), fill="#fff5dc")
            pen.text((44, 81), sub, font=font(23), fill="#c1d3d6")
            for i, (camera, title, color) in enumerate(
                zip(
                    cameras,
                    ("Released pilot", "Retry trial"),
                    ("#f0ce90", "#96e5d2"),
                    strict=True,
                )
            ):
                x = 46 + i * 624
                pen.text((x, 126), title, font=font(29, True), fill=color)
                image.paste(
                    camera.show(camera.photos[tick], (100, 0, 700, 600), (504, 504)),
                    (x + 22, 177),
                )
                total = sum(f <= tick for f in counts[i])
                caption = f"{total} gates cleared"
                if req and tick >= req["applied"]:
                    caption += "   /   Space received" if i else "   /   No retry"
                pen.text(
                    (x + 22, 701),
                    caption,
                    font=font(24, True),
                    fill="#edf4f4",
                )
            body = image.tobytes()
            for _ in range(hold):
                encoder.stdin.write(body)
            written += hold

        cues = {}
        scene(
            1,
            "Can it play a second round?",
            "October practice course    /    Two notebooks, the same first flight",
            32,
        )
        for tick in range(1, end, 8):
            scene(
                tick,
                "The same five gates",
                f"First flight    /    8× speed    /    Game clock {tick / 20:.2f} s",
            )
        cues["loss"] = written / 20
        scene(
            end,
            "Both pilots reach Game Over",
            f"The screen offers a retry at {end / 20:.2f} seconds.",
            45,
        )
        for tick in range(end, 897):
            speed = 4 if tick > end + 40 else 1
            if (tick - end) % speed:
                continue
            if req and tick == req["frame"]:
                cues["request"] = written / 20
                scene(
                    tick,
                    "One pilot presses Space",
                    f"The trial requests the restart at {tick / 20:.2f} seconds.",
                    32,
                )
            if req and tick == req["applied"]:
                cues["accepted"] = written / 20
                scene(
                    tick,
                    "The organizer accepts the key",
                    f"Space reaches the game at {tick / 20:.2f} seconds. The next camera picture still says Game Over.",
                    45,
                )
            if row["sessions"] and tick in row["sessions"][0]["gates"][:1]:
                cues["new_gate"] = written / 20
            scene(
                tick,
                "What the pilots do after the crash",
                f"{speed}× speed    /    Both game clocks {tick / 20:.2f} s",
            )
        cues["result"] = written / 20
        (session,) = row["sessions"]
        assert session["pictures_showing_game_over"] == session[
            "pictures_inspected"
        ] and session["visible_scores"] == [77]
        scene(
            896,
            f"{session['pictures_inspected']} pictures later, still Game Over",
            "The score stayed at 77. Neither plane started a second flight.",
            65,
        )
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Comparison video encoding failed")
    return dict(seconds=written / 20, cues=cues)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("movie", type=Path)
    args = cli.parse_args()
    (HERE / "film.json").write_text(
        json.dumps(build(args.games, args.movie), indent=2) + "\n"
    )
