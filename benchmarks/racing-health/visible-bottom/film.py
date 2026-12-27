"""Render the actual decision pictures, the measured sample and the recorded color experiments."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import Path as CameraPath

from PIL import Image, ImageDraw, ImageFont

from hosts import HERE, mac_rows, paired_cameras, read, turns
from check_finish import ORIGINAL

FONTS = HERE.parents[2] / "site/fonts"
INK = "#101b20"
WHITE = "#f8f5ec"
MUTED = "#bed0d1"
GREEN = "#8de9c2"
ORANGE = "#ffb384"
PANEL = "#21363f"
ZOOM = (111, 191, 146, 215)


@lru_cache(maxsize=24)
def font(size, bold):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(FONTS / name), size)


def label(draw, x, y, text, size, color=WHITE, bold=False, anchor="lt"):
    face = font(size, bold)
    bounds = draw.textbbox((x, y), text, font=face, anchor=anchor)
    assert 0 < bounds[0] and bounds[2] < 1280 and 0 < bounds[1] and bounds[3] < 720, text
    draw.text((x, y), text, font=face, fill=color, anchor=anchor)


def page(title, caption, source):
    picture = Image.new("RGB", (1280, 720), INK)
    draw = ImageDraw.Draw(picture)
    label(draw, 44, 30, "SDCP", 23, GREEN, True)
    label(draw, 132, 34, "OFF LINE    /    PRACTICE", 18, MUTED, True)
    label(draw, 1236, 34, source, 19, MUTED, True, "rt")
    label(draw, 42, 80, title, 42, WHITE, True)
    draw.line((44, 631, 1236, 631), fill="#375058", width=2)
    label(draw, 44, 659, caption, 25)
    return picture, draw


def command(row):
    if row["tool"] == "skip":
        return "Wait"
    assert row["tool"] == "sequence"
    first = row["params"]["steps"][0]
    assert first["keys"] == ["ArrowUp"] and first["duration_frames"] == 4
    return "Move up"


def footage(mac, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    cases = read(HERE / "swaps.json")
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == read(
        HERE.parents[1] / "odd-color-tiles/faint-colors/package.json")["agent"]
    tables, images = {}, {}
    for key in ("selected", "trial"):
        folder = mac / ("mac-" + key)
        if (folder / "practice.json").is_file():
            assert read(folder / "practice.json")["notebook_sha256"] == cases[key]["notebook"]
        else:
            package = HERE if key == "trial" else HERE.parents[1] / "odd-color-tiles/faint-colors"
            assert sha256((folder / "notebook/agent.py").read_bytes()).hexdigest() == read(package / "package.json")["agent"]
        tables[key] = mac_rows(folder)
        images[key] = {t: (folder / "opening" / f"{t:05d}.jpg").read_bytes() for t in range(4, 145, 4)}
    with paired_cameras(read(ORIGINAL / "crash/off_line-archive.json")) as archive:
        folder = CameraPath(archive, at="selected/off_line/")
        assert read(folder / "practice.json")["notebook_sha256"] == cases["selected"]["notebook"]
        tables["ubuntu"] = turns(folder)
        images["ubuntu"] = {t["frame"]: (folder / "pictures" / (t["image_sha256"] + ".jpg")).read_bytes()
                            for t in tables["ubuntu"][:16]}
    history = {name: [[t["tool"], t["params"]] for t in rows[:15]] for name, rows in tables.items()}
    assert history["ubuntu"] == history["selected"] == history["trial"]
    assert images["selected"][64] == images["trial"][64]
    hashes = {}
    for name, frames in images.items():
        hashes[name] = {}
        for tick, data in frames.items():
            row = tables[name][tick // 4 - 1]
            assert row["frame"] == tick and row["image_sha256"] == sha256(data).hexdigest()
            hashes[name][tick] = row["image_sha256"]
        assert tables[name][15]["race_score"] == 16
    original = HERE.parent / "stripe-followup/scores"
    assert images["ubuntu"][64] == (original / "ubuntu-64.jpg").read_bytes()
    assert images["selected"][64] == (original / "mac-64.jpg").read_bytes()
    labels = {name: command(rows[15]) for name, rows in tables.items()}
    assert labels == {"selected": "Wait", "trial": "Move up", "ubuntu": "Move up"}
    for name, index in (("ubuntu", 0), ("selected", 8), ("trial", 8)):
        test = cases["trial" if name == "trial" else "selected"]["cases"][index]
        assert not test["exchanged"] and test["command"] == [tables[name][15][k] for k in ("tool", "params")]
    boards = {key: {t: agent.track_image(raw) for t, raw in group.items()} for key, group in images.items()}
    return boards, labels, cases, hashes


def race(boards, labels, tick, closing):
    title = "The Mac took the new turn." if closing else "One driver on two computers"
    if closing:
        caption = "Both Mac runs received the same picture at 3.20 seconds."
    elif tick == 64:
        caption = "Same road. Both cars had 16 points. Then the driver gave two different commands."
    else:
        caption = "The first 15 decisions matched."
    panel, draw = page(title, caption, f"DECISION CAMERA     /     {tick / 20:.2f} s")
    pair = (("selected", "Mac before"), ("trial", "Mac after")) if closing else (
        ("ubuntu", "Ubuntu"), ("selected", "Mac"))
    for x, (name, heading) in zip((44, 666), pair):
        view = boards[name][tick].resize((404, 404), Image.Resampling.NEAREST)
        panel.paste(view, (x, 159))
        label(draw, x, 581, heading, 26, WHITE, True)
        if tick >= 64:
            cue = labels[name]
            color = ORANGE if cue == "Wait" else GREEN
            label(draw, x + 425, 314, "At 3.20 s", 20, MUTED)
            label(draw, x + 425, 350, cue, 31, color, True)
        else:
            label(draw, x + 425, 314, "Decision", 20, MUTED)
            label(draw, x + 425, 350, str(tick // 4), 41, GREEN, True)
    return panel


def closeup(boards, cases, corrected, highlight):
    if corrected:
        title = "I measured health from the bottom of the car."
        caption = "The white box measures health. Moving it up one row changed the Mac’s decision."
    else:
        title = "Two pixels changed the steering."
        caption = "I swapped colors between the two pictures. Any two marked pixels flipped the command."
    panel, draw = page(title, caption, "3.20 s     /     MAGNIFIED")
    pair = (("selected", 8, "Mac before"), ("trial", 8, "Mac after")) if corrected else (
        ("selected", 0, "Ubuntu"), ("selected", 8, "Mac"))
    for x, (role, index, name) in zip((44, 670), pair):
        case = cases[role]["cases"][index]
        board = boards["ubuntu" if index == 0 else "selected"][64]
        panel.paste(board.crop(ZOOM).resize((560, 384), Image.Resampling.NEAREST), (x, 155))
        if corrected:
            sx = x + (case["x"] - 5 - ZOOM[0]) * 16
            sy = 155 + (case["y"] - (role == "trial") - 6 - ZOOM[1]) * 16
            draw.rectangle((sx, sy, sx + 175, sy + 207), outline=WHITE, width=4)
            if highlight:
                draw.rectangle((sx, 155 + 19 * 16, sx + 175, 155 + 20 * 16 - 1), outline=INK, width=3)
        elif highlight:
            for col, row in cases[role]["cases"][7]["exchanged"]:
                px, py = x + (col - ZOOM[0]) * 16, 155 + (row - ZOOM[1]) * 16
                draw.rectangle((px, py, px + 15, py + 15), outline=WHITE, width=3)
        cue = command(dict(zip(("tool", "params"), case["command"])))
        label(draw, x, 564, name, 27, WHITE, True)
        label(draw, x + 189, 568, f'{case["fill"]} blue pixels', 22, MUTED)
        label(draw, x + 558, 564, cue, 27, GREEN if cue == "Move up" else ORANGE, True, "rt")
    return panel


def matrix(cases, visible):
    title = "I tested all 16 versions of the picture."
    panel, draw = page(title, "Every column is one color combination. The new reader chose up in all 16.",
                       "FIXED HISTORY     /     FRAME 64")
    for x, name in ((246, "Ubuntu"), (747, "Mac")):
        label(draw, x, 187, name, 23, MUTED, True)
        draw.line((x, 225, x + 488, 225), fill="#49636b", width=2)
    for i, row in enumerate(cases["selected"]["cases"]):
        x = 246 + 501 * (i // 8) + (i % 8) * 61
        for j, point in enumerate(cases["selected"]["cases"][7]["exchanged"]):
            color = WHITE if point in row["exchanged"] else "#536a74"
            draw.rectangle((x + 8 + j * 15, 256, x + 17 + j * 15, 265), fill=color)
    label(draw, 44, 250, "Pixels swapped", 21, MUTED)
    for y, role, title in ((304, "selected", "Before"), (437, "trial", "After")):
        label(draw, 44, y + 28, title, 30, WHITE, True)
        for i, row in enumerate(cases[role]["cases"]):
            x = 246 + 501 * (i // 8) + (i % 8) * 61
            wait = row["command"][0] == "skip"
            shade = ORANGE if wait else GREEN
            draw.rounded_rectangle((x, y, x + 54, y + 94), 7, fill=shade if i < visible else PANEL)
            if i < visible:
                label(draw, x + 27, y + 39, "Wait" if wait else "Up", 19, INK, True, "mt")
    return panel


def render(mac, source, kit, output):
    boards, labels, cases, hashes = footage(mac, source, kit)
    assert [sum(t["command"][0] == "skip" for t in cases[key]["cases"])
            for key in ("selected", "trial")] == [8, 0]
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
           "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
           "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    count = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:
        def show(image, ticks):
            nonlocal count
            raw = image.tobytes()
            for _ in range(ticks):
                writer.stdin.write(raw)
            count += ticks

        for tick in range(4, 65, 4):
            show(race(boards, labels, tick, False), 4 if tick < 64 else 48)
        for corrected in (False, True):
            show(closeup(boards, cases, corrected, False), 14)
            show(closeup(boards, cases, corrected, True), 74)
        for visible in range(1, 17):
            show(matrix(cases, visible), 3 if visible < 16 else 57)
        show(race(boards, labels, 64, True), 32)
        for tick in range(68, 145, 4):
            show(race(boards, labels, tick, True), 4)
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError("Encoding the decision replay failed")
    return dict(sha256=sha256(output.read_bytes()).hexdigest(), bytes=output.stat().st_size,
                frames=count, fps=20, seconds=count / 20, commands=labels, image_sha256=hashes)


if __name__ == "__main__":
    print(json.dumps(render(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
