"""Put the two original Linux practice cameras on one shared game clock."""

import argparse
from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

BG = "#151c23"
WHITE = "#f6f5f2"
MUTED = "#b8c5cb"
ACCENT = "#82d8b0"
FPS = 10
SPEED = 16
PANEL = (375, 491)
CROP = (143, 69, 698, 796)


class Camera:
    def __init__(self, root):
        self.root = root / "game"
        self.result = json.loads((root / "result.json").read_bytes())
        self.frames = {}
        packets = json.loads((self.root / "pictures.json").read_bytes())
        for p in packets:
            for time, key in [*p["recent"], (p["seconds"], p["image"])]:
                frame = round(time * 20)
                assert self.frames.setdefault(frame, key) == key
        self.times = sorted(self.frames)
        self.last_key = self.last_picture = None

    def panel(self, frame):
        tick = self.times[max(0, bisect_right(self.times, frame) - 1)]
        key = self.frames[tick]
        if key != self.last_key:
            raw = (self.root / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            with Image.open(BytesIO(raw)) as im:
                assert im.size == (840, 850)
                self.last_picture = (
                    im.convert("RGB").crop(CROP).resize(PANEL, Image.Resampling.LANCZOS)
                )
            self.last_key = key
        return self.last_picture, tick, key


def film(comparison, fresh, fonts, output, manifest):
    cameras = [Camera(comparison), Camera(fresh)]
    assert [c.result["case"] for c in cameras] == ["comparison", "fresh"]
    assert cameras[0].result["seed"] != cameras[1].result["seed"]
    sizes = [("dm-sans-bold.ttf", 29), ("dm-sans-bold.ttf", 21), ("dm-sans.ttf", 18)]
    title, label, body = [
        ImageFont.truetype(str(fonts / path), size) for path, size in sizes
    ]
    reviewed = json.loads(
        (Path(__file__).resolve().parent / "score-review.json").read_bytes()
    )
    last = max(c.times[-1] for c in cameras)
    sequence = [(i, False) for i in range(1, last, 20 * SPEED // FPS)] + [
        (last, True)
    ] * (FPS * 2)
    seen = []
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "816x680",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-threads",
            "2",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output),
        ],
        stdin=subprocess.PIPE,
    ) as encoder:
        for tick, finish in sequence:
            im = Image.new("RGB", (816, 680), BG)
            draw = ImageDraw.Draw(im)
            draw.text((24, 13), "2048 on Linux", font=title, fill=WHITE)
            draw.text(
                (24, 52),
                "Original game animations. One decision every 0.2 seconds.",
                font=body,
                fill=MUTED,
            )
            views = []
            for x, c, name in zip(
                (23, 418), cameras, ("Same board as the Mac run", "Fresh board")
            ):
                draw.text((x, 88), name, font=label, fill=ACCENT)
                picture, actual, digest = c.panel(tick)
                im.paste(picture, (x, 118))
                views.append([actual, digest])
            if finish:
                for x, c in zip((23, 418), cameras):
                    r = c.result
                    end = {
                        "win": "Win",
                        "loss": "Loss",
                        "unconfirmed": "No verified end message",
                    }[r["terminal"]]
                    ref = reviewed[r["case"] + "-finish"]
                    assert ref["image_sha256"] == r["finish_picture"]
                    score = ref["score"]
                    result = f"{end}  ·  {score:,} points" if score is not None else end
                    draw.text((x, 626), result, font=label, fill=WHITE)
            else:
                seconds = tick // 20
                draw.text(
                    (24, 629),
                    f"Game clock  {seconds // 60}:{seconds % 60:02d} / 12:00",
                    font=label,
                    fill=WHITE,
                )
                draw.text((418, 631), f"{SPEED}× playback", font=body, fill=MUTED)
            encoder.stdin.write(im.tobytes())
            seen.append(views)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg failed to encode the Linux replay")
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,nb_frames,avg_frame_rate",
                "-of",
                "json",
                str(output),
            ]
        )
    )["streams"][0]
    assert (
        probe["width"],
        probe["height"],
        probe["nb_frames"],
        probe["avg_frame_rate"],
    ) == (816, 680, str(len(seen)), f"{FPS}/1")
    manifest.write_text(
        json.dumps(
            dict(
                cases=["comparison", "fresh"],
                speed=SPEED,
                fps=FPS,
                first_tick=1,
                last_tick=last,
                mp4=sha256(output.read_bytes()).hexdigest(),
                source_frames=seen,
            ),
            separators=(",", ":"),
        )
        + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("comparison", "fresh", "fonts", "output", "manifest"):
        cli.add_argument(name, type=Path)
    film(**vars(cli.parse_args()))
