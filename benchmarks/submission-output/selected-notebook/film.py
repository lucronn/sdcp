"""Play the first twelve observed game seconds of four consecutive Mac games together."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps


HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
NAMES = {
    "off_line": "Off Line",
    "blarglike": "Blarglike",
    "cavebots": "Cavebots",
    "asteroid_capitalist": "Asteroid Capitalist",
}


def action(turn):
    name, params = turn["tool"], turn["params"]
    if name == "press_key":
        return "Press " + params["key"]
    if name in ("click", "move"):
        return f"{name.title()} at {params['x']}, {params['y']}"
    if name == "sequence":
        return f"Queue {len(params['steps'])} input steps"
    if name == "skip":
        return "Continue"
    return name.replace("_", " ").capitalize()


def render(root, output):
    listening = json.loads((root / "notebook/listening.json").read_bytes())
    receipt = json.loads((root / "practice.json").read_bytes())
    assert listening["notebook_sha256"] == receipt["notebook_sha256"]
    tracks = []
    for episode in receipt["episodes"]:
        folder = root / episode["evidence_directory"]
        turns = [
            json.loads(line)
            for line in (folder / "turns.jsonl").read_bytes().splitlines()
        ]
        pictures = {turn["frame"]: turn for turn in turns if turn["seconds"] <= 12}
        assert set(pictures) == set(range(4, 241, 4))
        tracks.append((NAMES[episode["game"]], folder, pictures))
    assert len(tracks) == 4
    title = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 39)
    name_font = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 24)
    normal = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 21)
    encoder = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x800",
        "-r",
        "5",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(encoder, stdin=subprocess.PIPE) as process:
        for frame in range(4, 241, 4):
            out = Image.new("RGB", (1280, 800), "#f6f3e9")
            d = ImageDraw.Draw(out)
            d.text(
                (32, 14),
                "One contest notebook plays four games",
                font=title,
                fill="#182b25",
            )
            d.text(
                (34, 68),
                "The games ran in sequence on Mac. Each panel shows the same moment in its own round.",
                font=normal,
                fill="#4c6258",
            )
            d.text(
                (1246, 22),
                f"{frame / 20:.1f} s",
                font=name_font,
                fill="#006b48",
                anchor="rt",
            )
            for i, (name, folder, pictures) in enumerate(tracks):
                x, y = 34 + i % 2 * 619, 114 + i // 2 * 336
                turn = pictures[frame]
                data = (folder / "opening" / f"{frame:05d}.jpg").read_bytes()
                assert sha256(data).hexdigest() == turn["image_sha256"]
                pic = ImageOps.contain(
                    Image.open(BytesIO(data)), (590, 278), Image.Resampling.LANCZOS
                )
                d.text((x, y), name, font=name_font, fill="#182b25")
                d.text(
                    (x + 590, y + 3),
                    action(turn),
                    font=normal,
                    fill="#006b48",
                    anchor="rt",
                )
                d.rectangle((x, y + 40, x + 590, y + 318), fill="#172124")
                out.paste(
                    pic, (x + (590 - pic.width) // 2, y + 40 + (278 - pic.height) // 2)
                )
            process.stdin.write(out.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("circuit", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.circuit, args.output)
