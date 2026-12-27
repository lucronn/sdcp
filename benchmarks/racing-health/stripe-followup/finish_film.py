"""Build the missed-point replay from the original camera and the two practice receipts."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from check_finish import HERE, ORIGINAL, paired_cameras, read

FONTS = HERE.parents[2] / "site/fonts"
INK = "#101b20"
PAPER = "#f6f5ec"
FAINT = "#b8c6c8"
MINT = "#8ae8bf"
APRICOT = "#ffb483"


@lru_cache(maxsize=24)
def font(size, bold):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def footage():
    from agent import track_image
    from race_score import read_race_score

    check = read(HERE / "scores/crash.json")
    metadata = read(ORIGINAL / "crash/off_line-archive.json")
    assert metadata["sha256"] == check["archive"]
    game = check["games"]["trial"]
    old, new = game["original"], game["recovered"]
    first, last = old["frame"], old["frame"] + 4
    assert game["agrees"] and new["score"] == old["score"] + 1 and new["frame"] == last - 1
    base = "trial/off_line/"
    boards = {}
    with paired_cameras(metadata) as archive:
        packets = json.loads(archive.read(base + "pictures.json"))
        keys = {round(t * 20): key for packet in packets for t, key in packet["recent"]}
        assert keys[first] == old["sha256"] and keys[last - 1] == new["sha256"]
        for frame in range(first - 42, last + 1):
            jpeg = archive.read(base + "pictures/" + keys[frame] + ".jpg")
            assert sha256(jpeg).hexdigest() == keys[frame]
            boards[frame] = track_image(jpeg)
    readings = [read_race_score(boards[i]) for i in range(first, last + 1)]
    assert readings == [("racing", old["score"])] * 3 + [("racing", new["score"]), ("menu", None)]
    return boards, old, new, readings


def frame_image(boards, old, new, readings, tick, scene):
    canvas = Image.new("RGB", (1280, 720), INK)
    draw = ImageDraw.Draw(canvas)

    def label(x, y, words, size, color=PAPER, bold=False, anchor="lt"):
        face = font(size, bold)
        left, top, right, bottom = draw.textbbox((x, y), words, font=face, anchor=anchor)
        assert 0 <= left < right < canvas.width and 0 <= top < bottom < canvas.height, words
        draw.text((x, y), words, font=face, fill=color, anchor=anchor)

    first = old["frame"]
    end = first + 4
    final = scene == "checked"
    label(44, 32, "SDCP", 24, MINT, True)
    label(133, 35, "OFF LINE    /    PRACTICE REPLAY", 18, FAINT, True)
    label(1235, 31, f"{tick / 20:.2f} s", 23, FAINT, True, "rt")
    title, hint = {
        "play": ("Can you spot the last point?", "Game speed   /   20 frames per second"),
        "card": ("The game says 1,909. I logged 1,908.", "The digit reader rejected the first digit on the result screen."),
        "step": ("My scorer checked every fourth frame.", "The game sent four pictures at once. I only scored the last one."),
        "found": ("The score hit 1,909 one frame before the crash.", "The start screen appeared 0.05 seconds later."),
        "checked": ("The new reader caught the last point.", "When the race ends, it checks the pictures that came with the menu."),
    }[scene]
    label(42, 80, title, 43, PAPER, True)
    canvas.paste(boards[tick].resize((482, 482), Image.Resampling.NEAREST), (44, 154))
    label(44, 665, f"Frame {tick:,}", 20, FAINT, True)
    label(1236, 665, hint, 22, FAINT, False, "rt")
    if scene in ("play", "card"):
        card = scene == "card"
        label(594, 192, "Result screen" if card else "Score in the corner", 28, PAPER, True)
        crop = (90, 84, 195, 104) if card else (6, 5, 64, 26)
        scale = 6 if card else 9
        picture = boards[tick].crop(crop)
        canvas.paste(picture.resize((picture.width * scale, picture.height * scale),
                                   Image.Resampling.NEAREST), (594, 255))
        if card:
            label(594, 462, "Saved by the original reader", 23, FAINT)
            label(589, 510, f'{old["score"]:,}', 83, APRICOT, True)
        else:
            label(594, 515, "Watch the number just before the crash.", 26, FAINT)
        return canvas

    label(574, 175, "Five consecutive frames", 24, PAPER, True)
    for index, (_, score) in enumerate(readings):
        x = 574 + index * 136
        seen = first + index <= tick
        accent = MINT if index == 3 else (APRICOT if index in (0, 4) else FAINT)
        active = (index == tick - first and not final) or (final and index == 3)
        draw.rounded_rectangle((x, 232, x + 122, 353), 9, fill="#203138",
                               outline=accent if active else "#203138", width=3)
        label(x + 61, 253, f"{first + index:,}", 19, FAINT, False, "mt")
        if seen:
            word = f"{score:,}" if score is not None else "Menu"
            label(x + 61, 299, word, 29, accent, True, "mt")
        if index in (0, 4):
            label(x + 61, 372, "Decision", 18, APRICOT, True, "mt")
    draw.line((574, 430, 1238, 430), fill="#33464e", width=2)
    label(574, 476, "Original reader", 24, FAINT, True)
    label(1236, 465, f'{old["score"]:,}', 45, APRICOT, True, "rt")
    if final:
        label(574, 564, "With the finish check", 24, MINT, True)
        label(1236, 553, f'{new["score"]:,}', 45, MINT, True, "rt")
    return canvas


def render(source, kit, output):
    sys.path[:0] = [str(source), str(kit)]
    boards, old, new, readings = footage()
    first = old["frame"]
    scenes = [("play", i, 1) for i in range(first - 42, first + 4)]
    scenes.append(("card", first + 4, 68))
    scenes.extend(("step", first + i, n) for i, n in enumerate((42, 19, 19)))
    scenes.extend([("found", first + 3, 68), ("checked", first + 4, 90)])
    output.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1280x720", "-r", "20", "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for scene, tick, count in scenes:
            picture = frame_image(boards, old, new, readings, tick, scene).tobytes()
            for _ in range(count):
                encoder.stdin.write(picture)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoder failed")
    frames = sum(count for _, _, count in scenes)
    return dict(sha256=sha256(output.read_bytes()).hexdigest(), bytes=output.stat().st_size,
                frames=frames, fps=20, seconds=frames/20, original=old, recovered=new,
                camera_start=first-42, camera_end=first+4, final_five_readings=readings)


if __name__ == "__main__":
    print(json.dumps(render(*(Path(arg).resolve() for arg in sys.argv[1:])), indent=2))
