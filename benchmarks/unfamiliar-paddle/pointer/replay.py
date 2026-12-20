"""Render the original synchronized Breakout pictures around the first incoming ball."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from boards import timeline
from check_external import contents


def render(baseline, trial, target, include_placement=False):
    runs = [contents(path) for path in (baseline, trial)]
    timeline_by_run = [{round(t * 20): key for t, key in timeline(run)} for run in runs]
    assert timeline_by_run[0][1] == timeline_by_run[1][1]
    if include_placement:
        from placement import placement
        position = placement(trial)
    size = (1024, 442)
    title = ImageFont.load_default(size=26)
    label = ImageFont.load_default(size=19)
    small = ImageFont.load_default(size=17)
    args = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", "1024x442", "-r", "20", "-i", "-", "-an", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart", str(target)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for tick in range(270 if include_placement else 375, 556):
            frame = Image.new("RGB", size, "#142128")
            draw = ImageDraw.Draw(frame)
            draw.text((20, 10), "Breakout with mouse controls", font=title, fill="#ffffff")
            draw.text((850, 17), f"Game time {tick / 20:.2f} s", font=small, fill="#c9d3d8")
            for col, name in enumerate(("Installed player", "Pointer-controlled paddle")):
                x = 20 + 504 * col
                draw.text((x, 53), name, font=label, fill="#ffffff")
                key = timeline_by_run[col][tick]
                raw = runs[col]["pictures/" + key + ".jpg"]
                with Image.open(BytesIO(raw)) as picture:
                    frame.paste(picture.convert("RGB").crop((160, 0, 640, 320)), (x, 86))
            if tick >= 536:
                caption = "The new player clears the last brick. The game deals a fresh board."
            elif tick >= 413:
                caption = "The installed player loses a life. The new player returns the ball."
            elif include_placement and tick / 20 >= position["first_pictured_in_position_s"]:
                caption = f'The paddle is in place {position["in_position_before_contact_s"]:.2f} game seconds before the return.'
            elif include_placement and tick / 20 >= position["request_s"]:
                caption = f'The new player requests a mouse move to x = {position["target_x"]}.'
            else:
                caption = "Both received the same opening pictures and the same mouse instructions."
            draw.text((20, 415), caption, font=small, fill="#e0eeee")
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "trial", "target"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--include-placement", action="store_true")
    render(**vars(parser.parse_args()))
