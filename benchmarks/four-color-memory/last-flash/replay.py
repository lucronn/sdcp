"""Show the first changed answer and the two final game counters on the same clock."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sequences"))
from film import INK, MUTED, PAPER, board, capture_frames, font

sys.path.remove(str(HERE.parent / "sequences"))

WIDTH, HEIGHT = 1080, 640


def render(games, case, results, output):
    record = results["games"][case]
    roles = ("release", "trial")
    source = {role: games / case / role for role in roles}
    pictures = {role: capture_frames(source[role]) for role in roles}
    turn = record["first_different_reply"]
    assert turn["same_pictures_through_decision"]
    split = turn["frame"]
    cue = record["trial"]["rounds"][1]["cues"][-1]
    start_answer = {role: record[role]["rounds"][1]["clicks"][0] for role in roles}
    first_end = round(20 * record["release"]["rounds"][1]["first_seen_s"])
    first_start = round(20 * cue["start"]) - 15
    score_frame = round(20 * record["trial"]["rounds"][-1]["first_seen_s"])
    columns = (50, 550)

    def draw_frame(frame, title, subtitle, closing=False):
        image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
        draw = ImageDraw.Draw(image)
        draw.text((43, 22), title, font=font(42, True), fill=INK)
        draw.text((45, 82), subtitle, font=font(23), fill=MUTED)
        for role, x, name in zip(
            roles,
            columns,
            ("Earlier SDCP · fixed wait", "Revised SDCP · last light"),
            strict=True,
        ):
            draw.text((x, 139), name, font=font(26, True), fill=INK)
            key = pictures[role][frame]
            image.paste(
                board(source[role] / "pictures" / (key + ".jpg")), (x + 24, 187)
            )
            turn_s = frame / 20
            if closing:
                digit = max(
                    int(n)
                    for n, t in record[role]["first_seen_s"].items()
                    if t <= turn_s
                )
                status = f"{digit} rounds complete"
            elif turn_s >= start_answer[role]["requested_s"]:
                answer = start_answer[role]
                status = f"First answer at {answer['requested_s']:.2f} s"
            elif frame >= split:
                status = "Still waiting"
            else:
                status = "Watching the sequence"
            draw.text((x + 24, 592), status, font=font(23, True), fill=INK)
        return image.tobytes()

    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        "20",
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
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:

        def repeat(pixels, times):
            for _ in range(times):
                proc.stdin.write(pixels)

        for frame in range(first_start, first_end + 1):
            subtitle = f"Same seed, both game cameras at {frame / 20:.2f} s. Playback at half speed."
            pixels = draw_frame(frame, "When can the player answer?", subtitle)
            repeat(pixels, 2)
            if frame == split:
                repeat(
                    draw_frame(
                        frame,
                        "The last light just went dark.",
                        "Both saw the same sequence. SDCP has enough evidence to answer.",
                    ),
                    38,
                )
        for frame in range(score_frame - 24, min(score_frame + 12, 1196) + 1):
            pixels = draw_frame(
                frame,
                "Same one-minute limit",
                f"Both game cameras at {frame / 20:.2f} s. The center digit counts completed rounds.",
                True,
            )
            repeat(pixels, 2)
        repeat(
            draw_frame(
                1196,
                "One more round in the same minute",
                "Final organizer pictures, 59.80 s. Every completed sequence was checked against the clicks.",
                True,
            ),
            68,
        )
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--case", default="a")
    args = cli.parse_args()
    render(
        args.games,
        args.case,
        json.loads((HERE / "results.json").read_bytes()),
        args.output,
    )
