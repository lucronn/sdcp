"""Show the real decision pictures from both macOS runs at game speed."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
NAMES = {"off_line": "Off Line", "blarglike": "Blarglike", "cavebots": "Cavebots",
         "asteroid_capitalist": "Asteroid Capitalist"}


def short_control(tool, params):
    if tool == "skip":
        return "No new input"
    if tool == "press_key":
        return "Press " + params["key"]
    if tool in ("move", "click"):
        return f"{tool.capitalize()} at ({params['x']}, {params['y']})"
    if tool == "sequence":
        steps = params["steps"]
        keys = sorted({key for step in steps for key in step.get("keys", [])})
        details = ", ".join(keys) if keys else "pointer or release"
        return f"{len(steps)}-step input   ·   {details}"
    return tool.replace("_", " ").capitalize()


def render(root, output):
    packets, moves = {}, {}
    for arm in ("named", "withheld"):
        folder = root / arm
        packets[arm] = json.loads((folder / "packets.json").read_bytes())
        moves[arm] = {}
        for game in packets[arm]:
            entries = (folder / "games" / game / "turns.jsonl").read_bytes().splitlines()
            moves[arm][game] = {r["frame"]: r for r in map(json.loads, entries)}
    title = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 39)
    label = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 25)
    body = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 23)
    small = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 19)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "1440x720", "-r", "5", "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "18", "-preset", "fast", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for game, name in NAMES.items():
            by_arm = {arm: {r["frame"]: r for r in games[game]} for arm, games in packets.items()}
            for frame in range(4, 600, 4):
                canvas = Image.new("RGB", (1440, 720), "#111b24")
                draw = ImageDraw.Draw(canvas)
                draw.text((35, 19), name, font=title, fill="#f3f4ed")
                draw.text((1405, 30), f"{frame / 20:.1f} game seconds", anchor="ra", font=body, fill="#d4ddd9")
                draw.text((35, 76), "Both players see the game and its instructions. Only one receives its title, ID and genre.", font=body, fill="#d4ddd9")
                actions = []
                for i, arm in enumerate(("named", "withheld")):
                    x = 35 + 695 * i
                    draw.text((x, 132), ("Name supplied" if arm == "named" else "Name withheld"),
                              font=label, fill=("#9edbd2" if arm == "named" else "#ffd48f"))
                    draw.rectangle((x, 182, x+674, 568), fill="#090f13")
                    row = by_arm[arm].get(frame)
                    if row is None:
                        draw.text((x+337,355), "No decision picture", anchor="mm", font=body, fill="white")
                        actions.append(None)
                        continue
                    path = root / arm / "decision-pictures" / (row["image"] + ".jpg")
                    assert sha256(path.read_bytes()).hexdigest() == row["image"]
                    with Image.open(path) as im:
                        view = ImageOps.contain(im.convert("RGB"), (674,386), Image.Resampling.LANCZOS)
                    canvas.paste(view, (x+(674-view.width)//2, 182+(386-view.height)//2))
                    move = moves[arm][game][frame]
                    actions.append((move["tool"], move["params"]))
                    draw.text((x, 584), short_control(move["tool"], move["params"]), font=label, fill="#f3f4ed")
                if None in actions:
                    verdict = "A decision was missed."
                else:
                    verdict = "Same control and parameters" if actions[0] == actions[1] else "Different controls or parameters"
                draw.text((35, 650), verdict, font=body, fill="#f3f4ed")
                draw.text((1405, 654), "Organizer camera  ·  5 decisions/s  ·  1× speed", anchor="ra", font=small,
                          fill="#b3c3c9")
                encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.root, args.output)
