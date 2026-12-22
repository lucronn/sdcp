"""Save or verify the two complete October feeds on their original 20 Hz camera clock."""

from argparse import ArgumentParser
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "card-pairs/color-borders"))
from game_film import frame_clock


def verify(folder, movie, clock):
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]
        )
    )
    (stream,) = info["streams"]
    assert (
        stream["codec_name"],
        stream["width"],
        stream["height"],
        stream["avg_frame_rate"],
    ) == ("h264", 800, 600, "20/1")
    assert (
        int(stream["nb_frames"]) == len(clock)
        and float(stream["duration"]) == len(clock) / 20
    )
    ticks = [1, 224, 448, 623, 896]
    for tick in ticks:
        frame = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{(tick - 1) / 20:.2f}",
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
        with (
            Image.open(BytesIO(frame)) as decoded,
            Image.open(folder / "pictures" / (clock[tick] + ".jpg")) as original,
        ):
            delta = ImageChops.difference(
                original.convert("RGB"), decoded.convert("RGB")
            )
            assert max(ImageStat.Stat(delta).mean) < 8
    with movie.open("rb") as body:
        digest = file_digest(body, "sha256").hexdigest()
    return dict(
        name=movie.name,
        bytes=movie.stat().st_size,
        sha256=digest,
        frames=len(clock),
        seconds=len(clock) / 20,
        size=[800, 600],
        fps=20,
        decoded_samples=ticks,
    )


def recording(folder, movie, *, check_only=False):
    clock = frame_clock(json.loads((folder / "pictures.json").read_bytes()))
    assert len(clock) == 896
    if check_only:
        return verify(folder, movie, clock)
    with TemporaryDirectory(dir=movie.parent) as temp:
        target = Path(temp) / movie.name
        with subprocess.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "image2pipe",
                "-framerate",
                "20",
                "-vcodec",
                "mjpeg",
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
                target,
            ],
            stdin=subprocess.PIPE,
        ) as encoder:
            for tick in range(1, len(clock) + 1):
                key = clock[tick]
                body = (folder / "pictures" / (key + ".jpg")).read_bytes()
                assert sha256(body).hexdigest() == key
                encoder.stdin.write(body)
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("Could not encode flight")
        result = verify(folder, target, clock)
        target.replace(movie)
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    args.destination.mkdir(exist_ok=True, parents=True)
    records = {
        role: recording(
            args.games / ("B-" + role),
            args.destination / ("october-" + role + "-flight.mp4"),
        )
        for role in ("released", "trial")
    }
    (HERE / "recordings.json").write_text(json.dumps(records, indent=2) + "\n")
