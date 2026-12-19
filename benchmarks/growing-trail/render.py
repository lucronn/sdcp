"""Show all three runs of the same 60-second Snake game on the organizer clock."""

from bisect import bisect_right
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from measure_trail import board, contents

HERE = Path(__file__).resolve().parent


def panel(role, score):
    files = contents(HERE / "games" / f"{role}-steer.tar.xz")
    ticks = {
        round(t * 20): key
        for row in json.loads(files["pictures.json"])
        for t, key in row["recent"]
    }
    assert len(ticks) == len(set(ticks)) == 1196
    photos = {}
    for key in set(ticks.values()):
        jpeg = files[f"pictures/{key}.jpg"]
        body, _ = board(jpeg, (800, 600))
        with Image.open(BytesIO(jpeg)) as original:
            photos[key] = (
                original.crop((200, 100, 600, 500)).convert("RGB"),
                len(body),
            )
    return ticks, photos, [event["confirmed_frame"] for event in score["events"]]


def render(output):
    untimed = json.loads((HERE / "games.json").read_bytes())["steer"]
    timed = json.loads((HERE / "timed-games.json").read_bytes())["steer"]
    roles = [
        ("control", "Previous contest player", untimed["control"]),
        ("trial", "First trail controller", untimed["trial"]),
        ("early", "Learns when a turn takes effect", timed["early"]),
    ]
    panels = [panel(role, score) for role, _, score in roles]
    assert all(ticks == panels[0][0].keys() for ticks in [p[0].keys() for p in panels])
    width, height = 1248, 536
    template = Image.new("RGB", (width, height), "#182027")
    layout = ImageDraw.Draw(template)
    heading = ImageFont.load_default(size=24)
    text = ImageFont.load_default(size=20)
    layout.text(
        (14, 12), "Snake   /   Same board, same controls", fill="white", font=heading
    )
    for i, (_, title, _) in enumerate(roles):
        layout.text((12 + i * 412, 59), title, fill="#d1e1df", font=text)
    argv = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        "20",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(argv, stdin=subprocess.PIPE) as ff:
        for tick in range(1, max(panels[0][0]) + 1):
            frame = template.copy()
            draw = ImageDraw.Draw(frame)
            draw.text(
                (width - 110, 13), f"{tick / 20:05.2f} s", fill="#d1e1df", font=text
            )
            for i, (ticks, photos, events) in enumerate(panels):
                x = 12 + 412 * i
                if tick not in ticks:
                    draw.text(
                        (x + 60, 260), "No picture received", fill="white", font=text
                    )
                    continue
                court, length = photos[ticks[tick]]
                frame.paste(court, (x, 89))
                draw.text(
                    (x, 503),
                    f"Food  {bisect_right(events, tick)}       Length  {length}",
                    fill="white",
                    font=text,
                )
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    render(HERE / "replay.mp4")
