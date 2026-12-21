"""Play one frame per actual decision; annotate only what arrived and the issued reply."""

import argparse
import json
import subprocess
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def font(size, bold=False):
    paths = (
        Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
        Path("/System/Library/Fonts/Supplemental") / ("Arial Bold.ttf" if bold else "Arial.ttf"),
    )
    return ImageFont.truetype(str(next(p for p in paths if p.is_file())), size)


def render(archive, output):
    with tarfile.open(archive) as ar:
        turns = [json.loads(line) for line in ar.extractfile("turns.jsonl")]
        frames = {}
        for key in {r["image_sha256"] for r in turns}:
            content = ar.extractfile(f"pictures/{key}.jpg").read()
            assert sha256(content).hexdigest() == key
            frames[key] = content
    assert [r["frame"] for r in turns] == list(range(4, 1200, 4))
    heading, value, body, note = font(34, True), font(32, True), font(26), font(23)
    ink, muted, green = "#192e2c", "#455954", "#14644d"
    repeats = 0
    with subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", "1280x720", "-framerate", "20", "-i", "-", "-an", "-c:v", "libx264",
        "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)
    ], stdin=subprocess.PIPE) as enc:
        for i, row in enumerate(turns):
            key = row["image_sha256"]
            repeat = i > 0 and turns[i - 1]["image_sha256"] == key
            repeats += int(repeat)
            frame = Image.new("RGB", (1280, 720), "#f8f7f1")
            with Image.open(BytesIO(frames[key])) as image:
                frame.paste(image.resize((780, 650), Image.Resampling.LANCZOS), (16, 53))
            d = ImageDraw.Draw(frame)
            d.text((20, 9), "Card memory", font=heading, fill=ink)
            d.text((803, 15), "One practice game at 4× speed", font=body, fill=muted)
            d.line((814, 67, 814, 692), fill="#c8cbc0", width=2)
            x = 842
            d.text((x, 92), f"Game clock   {row['seconds']:.1f} s", font=value, fill=ink)
            d.text((x, 196), "Picture received", font=body, fill=muted)
            d.text((x, 234), "Exact repeat" if repeat else "New picture", font=heading, fill=green if repeat else ink)
            d.text((x, 338), f"Decision {i + 1} of {len(turns)}", font=body, fill=muted)
            name = {"skip": "Wait", "click": "Click", "move": "Move pointer"}[row["tool"]]
            d.text((x, 377), name, font=heading, fill=ink)
            if "x" in row["params"]:
                xy = row["params"]
                d.text((x, 423), f"({xy['x']}, {xy['y']})", font=note, fill=muted)
            d.line((x, 522, 1236, 522), fill="#c8cbc0", width=2)
            d.text((x, 546), "Repeated pictures so far", font=body, fill=muted)
            d.text((x, 586), str(repeats), font=heading, fill=green)
            enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg did not finish the replay")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    render(**vars(cli.parse_args()))
