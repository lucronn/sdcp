"""Show a photographed gate and its actual reply clocks from each independent pair."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageStat

from assess import HERE, FLIGHT, ROLES, commands, read

sys.path.insert(0, str(FLIGHT))
from film import BG, BLUE, WHITE, MUTED, Camera, font

PANELS = (32, 655)
PANEL_SIZE = (592, 444)
FREQUENCY = 20
MONTHS = (("A", "September"), ("C", "November"), ("D", "December"))


def make(games, movie):
    result = read(HERE / "results.json")
    segments = []
    samples = []
    total = 0
    command = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x710",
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
        str(movie),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for case, month in MONTHS:
            data = result["flights"]["courses"][case]
            readers = [Camera(games / (case + "-" + role)) for role in ROLES]
            clocks = [
                {
                    v["frame"]: v["relay_ms"]
                    for v in commands(games / (case + "-" + role))
                }
                for role in ROLES
            ]
            passages = data["sides"]["baseline"]["passages"]
            gate = (
                passages[min(3, len(passages) - 1)]["inside"]["frame"]
                if passages
                else 82
            )
            end = min(max(readers[0].photos), max(100, gate + 39))
            start = end - 99
            segments.append(
                {
                    "course": month,
                    "starts_at": total / FREQUENCY,
                    "camera_first": start,
                    "camera_last": end,
                    "gate_at": (total + gate - start) / FREQUENCY if passages else None,
                }
            )
            base = Image.new("RGB", (1280, 710), BG)
            pen = ImageDraw.Draw(base)
            pen.text(
                (32, 18), f"{month}  /  Time to answer", font=font(38, True), fill=WHITE
            )
            pen.text(
                (32, 77),
                "Same course, two separate games. The organizer asks for a move every 200 ms.",
                font=font(23),
                fill=MUTED,
            )
            for x, role, label in zip(
                PANELS, ROLES, ("Released", "Trial"), strict=True
            ):
                value = data["first_life"][role]["p95_ms"]
                pen.text(
                    (x, 135),
                    f"{label}    95% within {value:.1f} ms",
                    font=font(26, True),
                    fill=WHITE,
                )
            for frame in range(start, end + 1):
                card = base.copy()
                pen = ImageDraw.Draw(card)
                for x, cam, times in zip(PANELS, readers, clocks, strict=True):
                    card.paste(cam.show(cam.photos[frame], None, PANEL_SIZE), (x, 185))
                    reply = times.get(frame - frame % 4)
                    caption = f"{frame / 20:.2f} s"
                    if reply is not None:
                        pen.rectangle((x, 638, x + 591, 644), fill="#364959")
                        filled = min(592, round(592 * reply / 200))
                        if filled:
                            pen.rectangle((x, 638, x + filled - 1, 644), fill=BLUE)
                        caption += f"   ·   Most recent reply {reply:.1f} / 200 ms"
                    pen.text((x, 655), caption, font=font(22), fill=BLUE)
                if frame == gate or frame == start:
                    samples.append((total, frame, readers))
                encoder.stdin.write(card.tobytes())
                total += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Flight film encoding failed")
    (stream,) = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]
        )
    )["streams"]
    assert (
        stream["codec_name"],
        stream["width"],
        stream["height"],
        stream["avg_frame_rate"],
        int(stream["nb_frames"]),
    ) == ("h264", 1280, 710, "20/1", total)
    for movie_frame, game_frame, readers in samples:
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{movie_frame / FREQUENCY:.2f}",
                "-i",
                movie,
                "-frames:v",
                "1",
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "-",
            ]
        )
        with Image.open(BytesIO(raw)) as decoded:
            for x, cam in zip(PANELS, readers, strict=True):
                original = cam.show(cam.photos[game_frame], None, PANEL_SIZE)
                actual = decoded.crop((x, 185, x + 592, 629)).convert("RGB")
                assert (
                    max(ImageStat.Stat(ImageChops.difference(original, actual)).mean)
                    < 8
                )
    return {
        "size": [1280, 710],
        "fps": FREQUENCY,
        "frames": total,
        "seconds": total / FREQUENCY,
        "segments": segments,
        "decoded_movie_frames": [sample[0] for sample in samples],
        "sha256": sha256(movie.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("movie", type=Path)
    args = cli.parse_args()
    print(json.dumps(make(args.games, args.movie), indent=2))
