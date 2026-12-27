"""Render a measured excerpt of the November 16 maze recording."""
import argparse
from functools import lru_cache
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from build_trial import BENCH, CAMERA, HERE, read
sys.path.insert(0, str(CAMERA))
from replay import frames, ledger

FONTS = BENCH.parent / "site/fonts"
PAPER, INK, MUTED = "#f4f3ed", "#0c2234", "#4a5b67"
TEAL, AMBER, LINE = "#006755", "#a94716", "#c9ceca"
MINT, GOLD = "#67ffcc", "#ffbb5e"
START, END = 796, 948
ROLES = ("selected", "trial")


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf"), size)


def label(draw, x, y, text, size, color=INK, bold=False, anchor="lm"):
    face = font(size, bold)
    left, _, right, _ = draw.textbbox((x, y), text, font=face, anchor=anchor)
    if left < 0 or right > 1440:
        raise ValueError(text)
    draw.text((x, y), text, fill=color, font=face, anchor=anchor)


def page(title, subtitle, corner):
    image = Image.new("RGB", (1440, 810), PAPER)
    draw = ImageDraw.Draw(image)
    label(draw, 48, 47, "SDCP     /     BLARGLIKE", 23, TEAL, True)
    label(draw, 1392, 47, corner, 23, MUTED, True, "rm")
    draw.line((48, 83, 1392, 83), fill=LINE, width=2)
    label(draw, 45, 136, title, 56, INK, True)
    label(draw, 48, 200, subtitle, 30, MUTED)
    return image, draw


def highlight(draw, tile, color):
    row, col = divmod(tile, 30)
    x = round(48 + (800 + (col - 14.5) * 1000 / 22 - 210) * .8)
    y = round(250 + (500 + (row - 9.5) * 1000 / 22 - 390) * .8)
    for dx in (-1, 1):
        for dy in (-1, 1):
            draw.line([(x + dx * 12, y + dy * 18), (x + dx * 18, y + dy * 18),
                       (x + dx * 18, y + dy * 12)], fill=color, width=3)


def board(image, draw, jpeg, state):
    with Image.open(BytesIO(jpeg)) as frame:
        crop = frame.crop((210, 390, 1370, 940)).resize((928, 440), Image.Resampling.LANCZOS)
    image.paste(crop, (48, 250))
    assert state["hud"]["floor"] == 6 and state["cells"].index(">") == 470
    highlight(draw, state["cells"].index("@"), MINT)
    highlight(draw, 470, GOLD)
    draw.rectangle((48, 690, 975, 755), INK)
    for x, name, color in [(75, "Player", MINT), (230, "Stairs", GOLD)]:
        draw.rectangle((x, 714, x + 15, 729), color)
        label(draw, x + 27, 721, name, 25, PAPER, True)
    label(draw, 947, 721, f"Floor 6    /    Score {state['hud']['score']}    /    {state['frame']/20:.1f} s",
          25, PAPER, False, "rm")


def square_pair(jpeg, event):
    import agent
    import jpeg_rows

    small = jpeg_rows.read_frame(jpeg, 1600, 1000, 2)
    pixels = jpeg_rows.MazeBoardFilter.create_half().read(small, pixels=True)
    row, col = divmod(event["tile"], 30)
    thumbnail = Image.frombytes("RGB", (720, 480), pixels)
    reduced = thumbnail.crop((24 * col, 24 * row, 24 * (col + 1), 24 * (row + 1)))
    original = Image.frombytes("RGB", (24, 24), jpeg_rows._maze_tile(jpeg, event["tile"]))
    assert sha256(original.tobytes()).hexdigest() == event["sha256"]
    for tile, expected in [(reduced, "#"), (original, ">")]:
        coverage = agent.rgb_coverage(agent.rgb_reader()[1], tile.tobytes(), 24, 24, 1, 1,
                                      b"1", agent.dungeon_mask_bytes(), 6, ())
        assert agent.dungeon_classes(coverage) == [expected]
    return reduced, original


def intro(jpeg, state, event):
    image, draw = page("The player mistook the stairs for a wall.", "It had to reopen the picture to see the stairs.",
                       "CONTEST PRACTICE     /     FLOOR 6")
    board(image, draw, jpeg, state)
    label(draw, 1020, 290, "The same square", 34, INK, True)
    label(draw, 1020, 336, "Two image sizes", 26, MUTED)
    for i, tile in enumerate(square_pair(jpeg, event)):
        x = 1020 + 198 * i
        image.paste(tile.resize((168, 168), Image.Resampling.NEAREST), (x, 389))
        label(draw, x + 84, 606, ["Half size", "Full size"][i], 25, MUTED, False, "mm")
        label(draw, x + 84, 649, ["Wall", "Stairs"][i], 34, [AMBER, TEAL][i], True, "mm")
    return image


def counter(jpeg, state, counts, scale):
    image, draw = page("How often did it look twice?",
                       "After one check, the new player reads the next pictures at full size.",
                       "RECORDED PLAY     /     REAL TIME")
    board(image, draw, jpeg, state)
    label(draw, 1020, 293, "Extra stair checks", 33, INK, True)
    for i, (name, role, color) in enumerate([("Before", "selected", AMBER), ("After", "trial", TEAL)]):
        y = 410 + 166 * i
        label(draw, 1020, y, name, 31, INK, True)
        label(draw, 1390, y - 5, str(counts[role]), 70, color, True, "rm")
        draw.rectangle((1020, y + 53, 1390, y + 73), LINE)
        draw.rectangle((1020, y + 53, 1020 + round(370 * counts[role] / scale), y + 73), color)
    label(draw, 1020, 719, "This stretch only", 25, MUTED)
    return image


def wrap_up(results):
    data = results["mac"]["replays"]["nov16"]
    stats = data["stairs"]
    first, last = [stats[r]["lower_checks"] for r in ROLES]
    image, draw = page(f"Same {data['turns']:,} moves. Less CPU time.",
                       f"Across the game, extra checks near the bottom fell from {first} to {last}.",
                       "FULL RECORDING     /     FOUR REPLAY PAIRS")
    draw.rectangle((48, 262, 1391, 650), INK)
    label(draw, 86, 323, "Total CPU time spent deciding", 35, PAPER, True)
    for i, name in enumerate(("mac", "ubuntu")):
        s = results[name]["replays"]["nov16"]
        x = 86 + 666 * i
        label(draw, x, 401, ("Mac", "Ubuntu")[i], 30, PAPER, True)
        label(draw, x + 552, 401, f"{s['cpu_saved_percent']:.1f}% less", 32, MINT, True, "rm")
        for j, role in enumerate(ROLES):
            y = 483 + 79 * j
            seconds = s["medians"][role]["total_ms"] / 1000
            label(draw, x, y, ("Before", "After")[j], 25, PAPER)
            draw.rectangle((x + 101, y - 16, x + 101 + round(seconds * 67), y + 16), (GOLD, MINT)[j])
            label(draw, x + 552, y, f"{seconds:.2f} s", 28, PAPER, True, "rm")
    label(draw, 48, 719, "Includes the faster score reader. The pictured score was 468 in both versions.",
          30, INK)
    return image


def render(camera, evidence, source, kit, destination):
    sys.path[:0] = [str(source), str(kit)]
    assert sha256((source / "agent.py").read_bytes()).hexdigest() == read(HERE / "package.json")["agent"]
    with gzip.open(evidence / "1/selected/states.json.gz") as f:
        states = {s["frame"]: s for s in json.load(f)}
    events = {}
    for role in ROLES:
        reads = read(evidence / (role + "-reads.json"))["exact_tiles"]
        events[role] = {r["frame"]: r for r in reads if START <= r["frame"] <= END and r["tile"] == 470}
    selected = {}
    for row, jpeg in frames(camera / "decisions.zst", ledger(camera)):
        if START <= row["frame"] <= END:
            assert states[row["frame"]]["jpeg"] == row["image_sha256"]
            selected[row["frame"]] = jpeg
    assert list(selected) == list(range(START, END + 1, 4))
    results = read(HERE / "results.json")
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2",
               "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
               str(destination)]
    counts = dict.fromkeys(ROLES, 0)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        def hold(image, n):
            data = image.tobytes()
            for _ in range(n):
                encoder.stdin.write(data)

        hold(intro(selected[START], states[START], events["selected"][START]), 40)
        for frame, jpeg in selected.items():
            for role in ROLES:
                counts[role] += int(frame in events[role])
            image = counter(jpeg, states[frame], counts, len(events["selected"]))
            hold(image, 2)
        hold(image, 12)
        hold(wrap_up(results), 60)
    if encoder.returncode:
        raise RuntimeError("Video encoding failed")
    receipt = dict(camera=read(evidence / "summary.json")["camera_sha256"], first_frame=START,
                   last_frame=END, step=4, game_fps=20, crop=[210, 390, 1370, 940], tile=470,
                   extra_checks={role: list(keys) for role, keys in events.items()},
                   sha256=sha256(destination.read_bytes()).hexdigest())
    (HERE / "film.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("camera", "evidence", "source", "kit", "destination"):
        parser.add_argument(name, type=Path)
    render(**vars(parser.parse_args()))
