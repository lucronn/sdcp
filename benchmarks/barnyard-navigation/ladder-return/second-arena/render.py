"""Render the actual observations from the second arena at their recorded intervals."""
import json
import subprocess
import tarfile
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from verify import HERE, check, picture, read


def label(draw, x, y, text, size, color):
    draw.text((x, y), text, font=ImageFont.load_default(size=size), fill=color)


def frame(source, row, start, step):
    names = ["Starting view", "Stepped left", "First correction to the right",
             "Second correction to the right", "Keys released"]
    canvas = Image.new("RGB", (972, 576), "#111926")
    draw = ImageDraw.Draw(canvas)
    label(draw, 20, 15, "Magadeath  /  Back to the starting view", 32, "#ffffff")
    label(draw, 22, 57, "SDCP follows the ladder. The pillar gives us a second way to check.", 20, "#c6d0dd")
    game = source.resize((470, 455), Image.Resampling.NEAREST)
    canvas.paste(game, (22, 97))
    label(draw, 520, 94, names[step], 24, "#ffffff")
    label(draw, 520, 133, f'{row["seconds"]:.2f} s since the starting picture', 16, "#a5b5c9")
    for title, key, box, dest_y in [
        ("Ladder rail", "rails", (21, 119, 71, 191), 179),
        ("Pillar edge", "pillar", (106, 67, 157, 139), 371),
    ]:
        left, top, right, bottom = box
        current = row[key][0] if key == "rails" else row[key]
        original = start[key][0] if key == "rails" else start[key]
        zoom = source.crop(box).resize(((right-left)*2, (bottom-top)*2), Image.Resampling.NEAREST)
        canvas.paste(zoom, (520, dest_y))
        mark = 520 + (original-left)*2
        draw.line((mark, dest_y, mark, dest_y+11), fill="#57dfbb", width=3)
        draw.line((mark, dest_y+133, mark, dest_y+143), fill="#57dfbb", width=3)
        label(draw, 645, dest_y+11, title, 23, "#ffffff")
        label(draw, 645, dest_y+50, f"{current-original:+d} pixels from start", 22, "#80e3c7")
        label(draw, 645, dest_y+91, f"Start {original}    Now {current}", 17, "#b7c9db")
    return canvas


def render():
    results = check()["ladder"][1:]
    with tarfile.open(HERE / "originals.tar.gz") as tape, tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        rows = json.loads(read(tape, "repeat-ladder.json"))["rows"][1:]
        manifest = []
        for i, (row, result) in enumerate(zip(rows, results, strict=True)):
            path = folder / f"still-{i}.png"
            frame(picture(tape, row["file"]), result, results[0], i).save(path)
            seconds = (rows[i+1]["observed_ns"]-row["observed_ns"])/1e9 if i+1 < len(rows) else 1.2
            manifest.extend((f"file '{path.name}'", f"duration {seconds:.6f}"))
        manifest.append(f"file '{path.name}'")
        listing = folder / "timeline.txt"
        listing.write_text("\n".join(manifest) + "\n")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat",
                        "-safe", "0", "-i", str(listing), "-vf", "fps=25", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart",
                        str(HERE / "replay.mp4")], check=True)


if __name__ == "__main__":
    render()
