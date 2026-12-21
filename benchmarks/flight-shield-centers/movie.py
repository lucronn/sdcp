"""Make an annotated photographic replay from the original evidence archive."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
BG, WHITE, GREY, LIME, GOLD = "#121920", "#f8fafb", "#b5c3cd", "#a9ed8b", "#ffd48d"


def label(draw, xy, text, size, color=WHITE, *, bold=False):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    draw.text(xy, text, fill=color, font=ImageFont.truetype(str(FONTS / name), size), anchor="lt")


def page(title):
    page = Image.new("RGB", (1280, 720), BG)
    draw = ImageDraw.Draw(page)
    label(draw, (48, 36), "SDCP   /   ASTEROID CAPITALIST", 23, LIME, bold=True)
    label(draw, (48, 85), title, 53, bold=True)
    draw.line((48, 161, 1232, 161), fill="#394752", width=2)
    return page, draw


def picture_card(image, seconds, title, line1, line2):
    card, draw = page(title)
    # The small box locates the separate, unaltered enlargement at right.
    frame = image.resize((720, 450), Image.Resampling.LANCZOS)
    card.paste(frame, (48, 198))
    draw.rectangle((48 + 339, 198 + 47, 48 + 381, 198 + 94), outline=GOLD, width=2)
    label(draw, (48, 668), f"Pilot flight    /    {seconds:.1f} s", 22, GREY)
    crop = image.crop((720, 105, 865, 217))
    crop = crop.resize((348, 269), Image.Resampling.NEAREST)
    card.paste(crop, (838, 225))
    label(draw, (838, 188), "SHIELD DETAIL", 21, GOLD, bold=True)
    label(draw, (818, 534), line1, 31, WHITE, bold=True)
    label(draw, (818, 588), line2, 25, GREY)
    return card


def result_card(result):
    card, draw = page("Two seeds, 90 seconds per flight.")
    label(draw, (50, 197), "Mac practice comparison", 25, GREY)
    cols = (50, 650, 966)
    for x, value in zip(cols, ("Player", "Game dollars", "Ships left")):
        label(draw, (x, 277), value, 25, GREY)
    for y, arm, name in ((342, "parent", "Installed player"), (432, "candidate", "Shield recheck")):
        label(draw, (cols[0], y), name, 39, bold=True)
        label(draw, (cols[1], y), f"${result['total_cash'][arm]:,}", 42, bold=True)
        label(draw, (cols[2], y), str(result["total_ships"][arm]), 42, bold=True)
    draw.line((50, 527, 1232, 527), fill="#394752", width=2)
    message = ("Passed the Mac test. Linux decides the release." if result["qualified_for_linux"]
               else "The installed player keeps its job.")
    label(draw, (50, 569), message, 37, LIME, bold=True)
    label(draw, (50, 654), "Combined results across both seeds. Dollars read from the game's HUD.", 22, GREY)
    return card


def render(archive, output):
    result = json.loads((HERE / "results.json").read_bytes())
    pilot = {e["frame"]: e for e in result["cases"]["pilot"]["disputed"]}
    assert pilot[492]["candidate"]["rechecked"] == [[99, 20]]
    assert pilot[496]["candidate"]["destination"] == [99, 20]
    assert pilot[492]["parent"]["destination"] is None and pilot[496]["parent"]["destination"] is None
    with tarfile.open(archive, "r:gz") as bundle:
        turns = {r["frame"]: r for r in map(json.loads, bundle.extractfile("cases/pilot/turns.jsonl"))}
        frames = []
        for key, title, line1, line2 in (
                (488, "Both players can see this shield.", "Both steer toward it.", "The icon is white."),
                (492, "A green streak passes beside it.", "Installed player turns away.", "The trial still sees the shield."),
                (496, "The streak is gone.", "The trial keeps steering.", "The installed player waits.")):
            row = turns[key]
            data = bundle.extractfile("pictures/" + row["image_sha256"] + ".jpg").read()
            with Image.open(BytesIO(data)) as image:
                frames.append(picture_card(image, row["seconds"], title, line1, line2))
    frames.append(result_card(result))
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for i, frame in enumerate(frames):
            frame.save(work / f"{i}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "1/4",
                        "-i", str(work / "%d.png"), "-vf", "fps=24", "-t", "16",
                        "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", str(output)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.archive, args.output)
