"""Play matched Mac gateway pictures with the original game clock at 20 fps."""

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from read_game import HERE, Game


def render(out, results, *, landing=False):
    if landing:
        cases = ["mac-endurance", "mac-landing"]
        names = ["Installed notebook", "Earlier jump"]
        title = "The jump that took the runner past 366"
        start, finish = 708, 1056
    else:
        cases = ["mac-control", "mac-installed"]
        names = ["Start-only control", "Installed notebook"]
        title = "Same course. One player times its jumps."
        start, finish = 80, 280
    games = {k: Game(HERE / (k + ".tar.xz")) for k in cases}
    fonts = HERE.parents[1] / "site/fonts"
    faces = {
        n: ImageFont.truetype(
            str(fonts / ("dm-sans-bold.ttf" if n >= 28 else "dm-sans.ttf")), n
        )
        for n in (20, 23, 28, 35, 42)
    }
    frames = list(range(start, finish + 1)) + [finish] * 20
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "20",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for f in frames:
            canvas = Image.new("RGB", (1280, 720), "#f4f5ee")
            pen = ImageDraw.Draw(canvas)

            def caption(x, y, value, size=20, color="#17302d"):
                pen.text((x, y), value, font=faces[size], fill=color, anchor="lt")

            caption(36, 26, title, 42)
            caption(
                38,
                86,
                f"Dinosaur through the contest gateway   /   {f / 20:.2f} game seconds",
                23,
            )
            for i, k in enumerate(cases):
                y = 143 + i * 274
                pen.line((38, y - 12, 1242, y - 12), fill="#9db2a4", width=2)
                picture = games[k].picture(f).convert("RGB").crop((0, 68, 800, 286))
                canvas.paste(
                    picture.resize((858, 234), Image.Resampling.LANCZOS), (38, y + 4)
                )
                run = results[k]
                caption(
                    925,
                    y + 16,
                    names[i],
                    28,
                )
                n = sum(p["behind"] <= f for p in run["clearances"])
                caption(925, y + 69, str(n), 42, "#00785f")
                caption(925, y + 125, "cactus groups cleared", 23)
                if run["first_game_over"] is not None and f >= run["first_game_over"]:
                    distance = run["last_reading"][1]
                    caption(925, y + 182, f"Game over at {distance}", 23, "#993c28")
            caption(
                38,
                684,
                "A clearance is counted after the obstacle passes behind the airborne runner.",
                20,
            )
            process.stdin.write(canvas.tobytes())
        process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError("FFmpeg failed to finish the replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--landing", action="store_true")
    a = parser.parse_args()
    games = json.loads((HERE / "first-runs.json").read_bytes())["games"]
    if a.landing:
        landing = json.loads((HERE / "landing-results.json").read_bytes())
        games["mac-landing"] = landing["hosts"]["mac"]["result"]
    render(a.output, games, landing=a.landing)
