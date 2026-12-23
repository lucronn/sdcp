"""Render synchronized player cameras and the score at the end of each tested life."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

from choices import HERE, ROAD

sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera
from obstacle_film import GREEN, INK, MUTED, PAPER, text

FPS = 10
WIDTH, HEIGHT = 960, 600
SECONDS_PER_LIFE = 13
LEAD = 3
PANELS = (72, 548)


def key_line(keys):
    return "   ".join("–" if not key else key[0].removeprefix("Arrow") for key in keys)


def end_line(end):
    return (
        f"{end['points']} points  ·  "
        + ("crash" if end["crashed"] else "clock")
        + f" at {end['frame'] / 20:.2f} s"
    )


def film(root, output):
    measure = json.loads((HERE / "measurements.json").read_bytes())
    targets = json.loads((HERE / "choices.json").read_bytes())
    assert measure["comparable"]

    # A repeat, when needed, can replace an ineligible first run on the same road.
    def selected(case):
        name = measure["selected_attempts"][case]
        group, actual = name.split("-", 1)
        assert actual == case
        return measure["attempts"][name], Camera(
            root / group / case / (ROAD + "-player")
        )

    control_row, control = selected("control")
    races = [(targets[case], *selected(case)) for case in ("first-life", "second-life")]
    duration = LEAD + 2 * SECONDS_PER_LIFE + 12
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{WIDTH}x{HEIGHT}",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for i in range(duration * FPS):
            time = i / FPS
            canvas = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
            draw = ImageDraw.Draw(canvas)
            if time < LEAD:
                text(draw, 57, 54, "OFF LINE  /  ORGANIZER PRACTICE", 19, GREEN, True)
                text(draw, 54, 131, "Could the same turn save the car", 47, INK, True)
                text(draw, 54, 193, "if it landed a little earlier?", 47, INK, True)
                text(
                    draw,
                    57,
                    334,
                    "One road. Two crashes. Three separate two-minute races.",
                    25,
                )
                text(
                    draw,
                    57,
                    398,
                    "Each trial moves one key to the front of a four-tick reply.",
                    25,
                )
                text(draw, 57, 527, "Each game tick takes 50 milliseconds.", 21, MUTED)
            elif time < LEAD + 2 * SECONDS_PER_LIFE:
                case = int((time - LEAD) // SECONDS_PER_LIFE)
                step = round((time - LEAD - case * SECONDS_PER_LIFE) * FPS)
                target, row, camera = races[case]
                control_end, trial_end = row["life"]["original"], row["life"]["earlier"]
                tick = target["frame"]
                text(
                    draw,
                    42,
                    28,
                    (
                        "Life one   /   Right 150 ms earlier",
                        "Life two   /   Left 100 ms earlier",
                    )[case],
                    37,
                    INK,
                    True,
                )
                if step < 24:
                    subtitle = "The same camera picture when the driver chooses its next four keys."
                elif step < 97:
                    tick += (step - 24) // 4 - 4
                    subtitle = f"Same race clock   {tick / 20:.2f} s     ·     One game tick every 0.4 s of video."
                else:
                    subtitle = "End of the tested life in each run. The game prints the score after a crash."
                text(draw, 43, 83, subtitle, 20, MUTED)
                for index, (name, cam, keys, end) in enumerate(
                    (
                        (
                            "Contest driver",
                            control,
                            target["original_keys"],
                            control_end,
                        ),
                        ("Earlier turn", camera, target["replacement_keys"], trial_end),
                    )
                ):
                    x = PANELS[index]
                    color = GREEN if index else INK
                    text(draw, x, 128, name, 26, color, True)
                    current = tick if step < 97 else min(end["frame"], max(cam.frames))
                    canvas.paste(cam.at(current, 336), (x, 171))
                    text(
                        draw,
                        x,
                        528,
                        key_line(keys) if step < 97 else end_line(end),
                        22,
                        color,
                        True,
                    )
                text(draw, 43, 573, "Recorded player camera  ·  Road 259721", 17, MUTED)
            elif time < duration - 6:
                _, right_row, right_camera = races[0]
                last = min(max(control.frames), max(right_camera.frames))
                text(
                    draw,
                    40,
                    30,
                    "The restart after the earlier right turn",
                    38,
                    INK,
                    True,
                )
                text(
                    draw,
                    42,
                    89,
                    f"Final player cameras at {last / 20:.2f} s. Each score belongs to the current life.",
                    21,
                    MUTED,
                )
                for x, label, cam, result in zip(
                    PANELS,
                    ("Contest driver", "Right 150 ms earlier"),
                    (control, right_camera),
                    (control_row, right_row),
                ):
                    text(draw, x, 130, label, 25, INK, True)
                    canvas.paste(cam.at(last, 336), (x, 173))
                    text(
                        draw,
                        x,
                        533,
                        f"Life {1 + len(result['cards'])}   ·   {result['final']} points",
                        25,
                        GREEN,
                        True,
                    )
            else:
                text(draw, 48, 51, "What happened to each life?", 43, INK, True)
                text(
                    draw,
                    51,
                    127,
                    "Pictured points at the end of the affected life",
                    24,
                    MUTED,
                )
                for x, name in zip(
                    (53, 242, 594), ("Life", "Contest driver", "Earlier turn")
                ):
                    text(draw, x, 223, name, 23, MUTED, True)
                for j, (_, row, _) in enumerate(races):
                    y = 288 + j * 91
                    text(draw, 52, y, ("One", "Two")[j], 31, INK, True)
                    for x, key in ((243, "original"), (594, "earlier")):
                        end = row["life"][key]
                        text(
                            draw,
                            x,
                            y,
                            f"{end['points']} points",
                            31,
                            GREEN if key == "earlier" else INK,
                            True,
                        )
                        text(
                            draw,
                            x,
                            y + 39,
                            ("Crash" if end["crashed"] else "Clock")
                            + f" at {end['frame'] / 20:.2f} s",
                            19,
                            MUTED,
                        )
                text(
                    draw,
                    51,
                    525,
                    "One road in practice. The contest download stays the same.",
                    23,
                )
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg could not encode the comparison")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    film(args.root, args.output)
