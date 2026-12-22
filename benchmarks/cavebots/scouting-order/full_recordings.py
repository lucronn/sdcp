"""Encode or check a complete Cavebots camera recording, keeping its original 20 Hz clock."""

import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageStat

from scouting_video import font

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "card-pairs/color-borders"))
from game_film import frame_clock
sys.path.pop(0)


def missing_picture(tick):
    image = Image.new("RGB", (1600, 900), "#16232a")
    pen = ImageDraw.Draw(image)
    pen.text((800, 420), "No camera frame delivered", font=font(48, True), anchor="mm", fill="white")
    pen.text((800, 505), f"Game time   {tick / 20:.2f} s", font=font(32), anchor="mm", fill="#acbec5")
    data = BytesIO()
    image.save(data, format="JPEG", quality=95)
    return data.getvalue()


def check(folder, movie, clock, count):
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie])
    stream, = json.loads(probe)["streams"]
    assert (stream["codec_name"], stream["width"], stream["height"]) == ("h264", 1600, 900)
    assert stream["avg_frame_rate"] == "20/1" and int(stream["nb_frames"]) == count
    assert float(stream["duration"]) == count / 20
    missing = sorted(set(range(1, count + 1)) - clock.keys())
    intervals = [tick for tick in missing if tick - 1 in clock or tick == 1]
    ticks = sorted({1, count // 4, count // 2, count * 3 // 4, count, *intervals})
    maximum = 0.0
    for tick in ticks:
        frame = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-threads", "2",
                                        "-ss", f"{(tick - 1) / 20:.2f}", "-i", movie, "-frames:v", "1",
                                        "-f", "image2pipe", "-c:v", "png", "-"])
        source = folder / "pictures" / (clock[tick] + ".jpg") if tick in clock else BytesIO(missing_picture(tick))
        with Image.open(source) as original, Image.open(BytesIO(frame)) as decoded:
            delta = ImageChops.difference(original.convert("RGB"), decoded.convert("RGB"))
            maximum = max(maximum, max(ImageStat.Stat(delta).mean))
    assert maximum < 8.0, (movie.name, maximum)
    with movie.open("rb") as body:
        digest = file_digest(body, "sha256").hexdigest()
    return dict(name=movie.name, sha256=digest, bytes=movie.stat().st_size, frames=count, seconds=count/20,
                delivered_frames=len(clock), unavailable_ticks=missing, size=[1600, 900], checked_ticks=ticks, max_sampled_channel_mean_error=round(maximum, 4))


def recording(folder, movie, *, check_only=False):
    clock = frame_clock(json.loads((folder / "pictures.json").read_bytes()), allow_gaps=True)
    practice = json.loads((folder / "practice.json").read_bytes())
    count = round(practice["minutes"] * 60 * 20) - 4
    assert max(clock) <= count
    if not check_only:
        with TemporaryDirectory(dir=movie.parent) as work:
            target = Path(work) / movie.name
            cmd = ["ffmpeg", "-v", "error", "-f", "image2pipe", "-framerate", "20", "-threads", "2",
                   "-vcodec", "mjpeg", "-i", "-", "-an", "-filter_threads", "1", "-c:v", "libx264",
                   "-preset", "veryfast", "-threads", "2", "-crf", "20", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(target)]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
                for tick in range(1, count + 1):
                    if tick not in clock:
                        encoder.stdin.write(missing_picture(tick))
                        continue
                    key = clock[tick]
                    jpeg = (folder / "pictures" / (key + ".jpg")).read_bytes()
                    if sha256(jpeg).hexdigest() != key:
                        raise ValueError(f"Original picture differs at {tick / 20:.2f} seconds")
                    encoder.stdin.write(jpeg)
                encoder.stdin.close()
                if encoder.wait():
                    raise RuntimeError("Could not encode the game camera")
            receipt = check(folder, target, clock, count)
            target.replace(movie)
        return receipt
    return check(folder, movie, clock, count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("movie", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(json.dumps(recording(args.folder, args.movie, check_only=args.check), indent=2))
