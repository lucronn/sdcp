"""Draw the player's recorded position estimates alongside the organizer's actual camera."""

from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from distant_step import journal
from survey_review import photo

HERE = Path(__file__).resolve().parent


def render(game, route, card, output, course):
    assert card["verified_finish"] and route["positions"]
    _, turns, _, pictures = journal(game)
    assert len(turns) == route["matching_decisions"]
    ticks = sorted(pictures)
    finish = round(20 * card["first_of_three_result_frames"]["seconds"])
    close = round(20 * card["green_before_card"]["seconds"])
    stops = route["positions"]
    arrivals = [round(20 * row["seconds"]) for row in stops]
    assert all(pictures[t] == row["picture"] for t, row in zip(arrivals, stops))
    coords = [(0, 0), *(tuple(stop["local_position"]) for stop in stops)]
    xs, ys = zip(*coords)
    distance = min(34, 425 / max(max(xs) - min(xs), 1), 370 / max(max(ys) - min(ys), 1))
    center_x = (min(xs) + max(xs)) / 2
    center_y = (min(ys) + max(ys)) / 2
    points = [
        (round(866 + (x - center_x) * distance), round(371 - (y - center_y) * distance))
        for x, y in coords
    ]
    start_slow = max(ticks[0], close - 45)
    # Sample the original clock at ten times speed, then show contact and the printed score at real time.
    fps = 15
    fast = [
        round(ticks[0] + i * 20 * 10 / fps) for i in range(1 + int((start_slow - ticks[0]) * fps / 200))
    ]
    slow = [
        round(start_slow + i * 20 / fps) for i in range(1 + round((finish + 48 - start_slow) * fps / 20))
    ]
    font_path = HERE.parents[1] / "site/fonts/dm-sans.ttf"
    title, label, note, count = [ImageFont.truetype(str(font_path), size) for size in (37, 25, 19, 35)]
    displayed = ".".join(card["printed_time"].rsplit(":", 1))
    with subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1176x730",
            "-r",
            str(fps),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            output,
        ],
        stdin=subprocess.PIPE,
    ) as enc:
        for target in [*fast, *slow]:
            tick = ticks[bisect_right(ticks, target) - 1]
            canvas = Image.new("RGB", (1176, 730), "#122427")
            draw = ImageDraw.Draw(canvas)
            draw.text((28, 14), f"Finding the {course} exit from the camera", font=title, fill="#F5F2E8")
            draw.text((30, 77), "Original game camera", font=label, fill="#F5F2E8")
            draw.text((620, 77), "Route estimated from observed movement", font=label, fill="#F5F2E8")
            with photo(game, pictures[tick]) as frame:
                view = frame.crop((200, 80, 800, 680)).resize((550, 550), Image.Resampling.LANCZOS)
                canvas.paste(view, (30, 121))
            draw.rounded_rectangle((618, 121, 1146, 578), radius=12, fill="#1B3235")
            n = bisect_right(arrivals, tick)
            if n:
                draw.line(points[: n + 1], fill="#A1E7CE", width=4, joint="curve")
            for x, y in set(points[: n + 1]):
                draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill="#A1E7CE")
            x, y = points[n]
            draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill="#E9BC75", outline="#152627", width=2)
            draw.text((620, 598), f"{n} mapped walks", font=count, fill="#A1E7CE")
            if tick >= finish:
                draw.text((620, 650), f"Game finish    {displayed}", font=label, fill="#F5F2E8")
            else:
                draw.text(
                    (620, 650),
                    "A point appears after the player checks a walk.",
                    font=note,
                    fill="#C1D2CF",
                )
            speed = "10×" if target < start_slow else "1×"
            draw.text(
                (30, 690),
                f"Organizer clock   {tick / 20:.2f} s     ·     Playback   {speed}",
                font=note,
                fill="#C1D2CF",
            )
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("game", "route", "card", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("course")
    a = cli.parse_args()
    render(a.game, json.loads(a.route.read_bytes()), json.loads(a.card.read_bytes()), a.output, a.course)
