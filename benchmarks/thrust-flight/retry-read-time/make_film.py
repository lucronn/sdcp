"""Pair each pilot's original camera from one second before impact to the last frame."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageStat

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import film as camera


def verify(movie, cameras, ticks, start, end):
    info = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]
    )
    (stream,) = json.loads(info)["streams"]
    assert (
        stream["codec_name"],
        stream["width"],
        stream["height"],
        stream["avg_frame_rate"],
        int(stream["nb_frames"]),
    ) == ("h264", 1280, 710, "20/1", end - start + 1)
    for tick in ticks:
        data = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{(tick - start) / 20:.2f}",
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
        with Image.open(BytesIO(data)) as frame:
            for x, cam in zip((32, 655), cameras.values(), strict=True):
                expected = cam.show(cam.photos[tick], None, (592, 444))
                actual = frame.crop((x, 185, x + 592, 629)).convert("RGB")
                assert (
                    max(ImageStat.Stat(ImageChops.difference(expected, actual)).mean)
                    < 8
                )


def make(games, movie):
    live = json.loads((HERE / "games.json").read_bytes())
    times = json.loads((HERE / "reads.json").read_bytes())["summary"]
    roles = ("baseline", "candidate")
    cameras = {role: camera.Camera(games / ("B-" + role)) for role in roles}
    loss = live["baseline"]["losses"][0]["frame"]
    start = loss - 20
    end = min(max(c.photos) for c in cameras.values())
    base = Image.new("RGB", (1280, 710), camera.BG)
    draw = ImageDraw.Draw(base)
    draw.text(
        (32, 16),
        "Reading the flight’s retry prompt",
        font=camera.font(40, True),
        fill=camera.WHITE,
    )
    draw.text(
        (32, 76),
        "Prompt-read time on the same 50 pictures  ·  95th percentile, including JPEG decode",
        font=camera.font(24),
        fill=camera.MUTED,
    )
    for x, role, label in zip(
        (32, 655), roles, ("Released reader", "Trial reader"), strict=True
    ):
        draw.text((x, 130), label, font=camera.font(29, True), fill=camera.WHITE)
        draw.text(
            (x + 310, 130),
            f"{times[role]['p95_ms']:.2f} ms",
            font=camera.font(29, True),
            fill=camera.BLUE,
        )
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
        for tick in range(start, end + 1):
            card = base.copy()
            for x, cam in zip((32, 655), cameras.values(), strict=True):
                card.paste(cam.show(cam.photos[tick], None, (592, 444)), (x, 185))
            caption = f"October practice   ·   Two separate runs   ·   Game clock {tick / 20:.2f} s   ·   Original speed"
            ImageDraw.Draw(card).text(
                (32, 655), caption, font=camera.font(25), fill=camera.MUTED
            )
            encoder.stdin.write(card.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoding the flight comparison failed")
    reset = live["candidate"]["sessions"][0]["reset"]["frame"]
    samples = [start, loss, reset, end]
    verify(movie, cameras, samples, start, end)
    return {
        "start_frame": start,
        "end_frame": end,
        "fps": 20,
        "frames": end - start + 1,
        "seconds": (end - start + 1) / 20,
        "size": [1280, 710],
        "decoded_camera_frames": samples,
        "reset_at": (reset - start) / 20,
        "sha256": sha256(movie.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("movie", type=Path)
    args = cli.parse_args()
    print(json.dumps(make(args.games, args.movie), indent=2))
