"""Show which native pixels actually reached the label reader on the saved opening."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ART = run_path(str(HERE.parents[1] / "film.py"))
text, read = ART["text"], ART["read"]
PAPER, INK, GREEN, GRAY = (ART[k] for k in ("PAPER", "INK", "GREEN", "GRAY"))
SIZE = (1120, 632)


def recorded_regions():
    data = read(HERE / "ubuntu-readings.json")
    before, after = (data["panels"][role][0] for role in ("previous", "trial"))
    camera = HERE.parents[1] / "ubuntu-opening.jpg"
    assert before["camera"] == after["camera"] == sha256(camera.read_bytes()).hexdigest()
    assert before["crops"] == after["crops"] and before["point"] == after["point"]
    with Image.open(camera) as original:
        image = original.convert("RGB")
    (call,) = after["native_calls"]
    boxes = call["boxes"]
    for box, evidence in zip(boxes, before["crops"], strict=True):
        region = image.crop(box).convert("L")
        assert list(region.size) == evidence["size"] and sha256(region.tobytes()).hexdigest() == evidence["sha256"]
    return image, boxes, data


def intro(image, boxes):
    frame = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(frame)
    text(draw, (38, 22), "Two buttons in a 1.5-megapixel picture", 43, True)
    text(draw, (40, 86), "Both players received this exact JPEG from the game.", 25, color=GRAY)
    frame.paste(image.resize((600,390), Image.Resampling.LANCZOS), (38, 158))
    text(draw, (675, 184), "What the game asks", 27, True)
    text(draw, (675, 235), "Choose the named button.", 25)
    for i, box in enumerate(boxes[1:]):
        crop = image.crop(box)
        frame.paste(crop.resize((crop.width*2, crop.height*2), Image.Resampling.NEAREST), (675, 317+90*i))
    text(draw, (38, 570), "Each reader first locates possible labels in a 320-pixel-wide thumbnail.", 23, color=GRAY)
    return frame


def output_view(image, boxes, data):
    frame = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(frame)
    text(draw, (38, 18), "What the full-resolution reader returned", 42, True)
    text(draw, (40, 82), "The old path returned the whole menu. The new path returned three rectangles.", 24, color=GRAY)
    retained = Image.new("RGB", image.size, "#303b41")
    for box in boxes:
        retained.paste(image.crop(box), tuple(box[:2]))
    for i, (title, view, role) in enumerate((("Full picture", image, "previous"), ("Requested regions", retained, "trial"))):
        x, y = 38 + 552*i, 174
        text(draw, (x, 128), title, 27, True)
        w, h = 500, 325
        frame.paste(view.resize((w, h), Image.Resampling.LANCZOS), (x, y))
        if i:
            for left, top, right, bottom in boxes:
                rect = (x+round(left*w/image.width)-2, y+round(top*h/image.height)-2,
                        x+round(right*w/image.width)+2, y+round(bottom*h/image.height)+2)
                draw.rectangle(rect, outline="#7fddbe", width=2)
        text(draw, (x, 510), f'{data["pixels"][role]:,} RGB pixels', 30, True, GREEN if i else INK)
    text(draw, (38, 574), "The labels matched byte for byte. Both players chose the same button.", 24, color=GRAY)
    return frame


def timings(results):
    frame = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(frame)
    text(draw, (38, 22), "Did it buy time in the game?", 44, True)
    text(draw, (40, 88), "Ubuntu medians · same menu and same reader after the crops", 25, color=GRAY)
    data = results["readings"]["ubuntu"]
    rows = (("Prepare the crops", data["crop_ms"], "40 pairs"),
            ("Choose the button", data["decision_ms"], "8 fresh pairs"),
            ("First live reply", results["median_first_ms"], "4 game pairs"))
    for i, (label, values, trials) in enumerate(rows):
        y = 184 + 108*i
        draw.line((40, y-12, 1077, y-12), fill="#d1d7d1")
        text(draw, (40, y+5), label, 29, True)
        text(draw, (405, y+5), f'{values["previous"]:.1f} → {values["trial"]:.1f} ms', 31, True, GREEN)
        text(draw, (838, y+8), trials, 24, color=GRAY)
    complete = results["complete_games"]
    text(draw, (40, 530), f'Games meeting the timing target: {complete["previous"]}/4 before, {complete["trial"]}/4 after.', 27, True)
    return frame


def public_game(root):
    pair = read(HERE / "public-game.json")["serif"]
    assert pair["previous"]["opening"] == pair["trial"]["opening"] and pair["previous"]["seed"] == pair["trial"]["seed"]
    feeds = {r: ART["delivered"](root / r) for r in ("previous", "trial")}
    assert all(set(feed) == set(range(1, 597)) for feed in feeds.values())
    for n in range(120):
        tick = min(596, 507+n)
        frame = Image.new("RGB", SIZE, PAPER)
        draw = ImageDraw.Draw(frame)
        text(draw, (37, 16), "The two public downloads playing the same game", 39, True)
        text(draw, (39, 78), f"Game clock {tick/20:.2f} s  ·  original Mac organizer cameras", 24, color=GRAY)
        for i, (role, title) in enumerate((("previous", "Earlier practice download"), ("trial", "New text reader"))):
            x = 37+552*i
            text(draw, (x, 135), title, 26, True)
            capture = root / role / "pictures" / (feeds[role][tick]["jpeg"] + ".jpg")
            frame.paste(ART["picture"](capture, (501, 325)), (x, 183))
            game = pair[role]
            if tick == 596:
                text(draw, (x, 530), f'{game["rounds"]} verified rounds', 30, True, GREEN if i else INK)
        text(draw, (37, 583), "These downloads differ by the whole text reader, including the new crop path.", 22, color=GRAY)
        yield frame


def render(movie, poster, game_archive):
    image, boxes, data = recorded_regions()
    slides = (intro(image, boxes), output_view(image, boxes, data), timings(read(HERE / "results.json")))
    slides[1].save(poster)
    movie.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1120x632", "-r", "20", "-i", "pipe:", "-an", "-c:v", "libx264",
               "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(movie)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for i, (slide, count) in enumerate(zip(slides, (62, 94, 100), strict=True)):
            if i:
                for step in range(1, 7):
                    encoder.stdin.write(Image.blend(slides[i-1], slide, step/7).tobytes())
            raw = slide.tobytes()
            for _ in range(count):
                encoder.stdin.write(raw)
        for frame in public_game(game_archive):
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("movie", type=Path)
    cli.add_argument("poster", type=Path)
    cli.add_argument("game_archive", type=Path, help="Extracted serif directory from public-game.tar.gz")
    args = cli.parse_args()
    render(args.movie, args.poster, args.game_archive)
