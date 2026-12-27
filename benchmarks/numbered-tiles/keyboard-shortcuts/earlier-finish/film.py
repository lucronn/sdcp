"""Cut an annotated race from two scored Fifteen cameras, keeping both clocks in sync."""
import argparse
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[3] / "site/fonts"
WIDTH, HEIGHT, FPS = 1440, 900, 20
BG, PANEL, RULE = "#081621", "#132634", "#34505c"
WHITE, MUTED = "#f5f9fb", "#bfd2dd"
GOLD, MINT = "#ffd180", "#72f2cd"
SIZE = 480


def read(path):
    return json.loads(path.read_bytes())


@lru_cache(maxsize=12)
def font(size, bold=True):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(FONTS / name), size)


@lru_cache(maxsize=6)
def board(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != path.stem:
        raise ValueError(f"Camera checksum failed at {path.name}")
    with Image.open(BytesIO(raw)) as image:
        if image.size != (840, 700):
            raise ValueError("Expected the registered Fifteen viewport")
        # The 192-pixel board starts at (324, 197). Keep four pixels of its bezel.
        crop = image.convert("RGB").crop((320, 193, 520, 393))
        return crop.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


class Camera:
    def __init__(self, root, case, role, row):
        game = root / "games" / f"{case}-{role}" / "game"
        self.finish = round(row["won_s"] * FPS)
        self.notebook = read(game / "notebook/listening.json")["notebook_sha256"]
        swaps = (root / case / f"{role}-swaps.json").read_bytes()
        if self.notebook != row["notebook"] or sha256(swaps).hexdigest() != row["swaps_sha256"]:
            raise ValueError(f"Different {role} notebook or scored moves")
        self.moves = json.loads(swaps)
        self.frames = [m["frame"] for m in self.moves]
        if (not row["complete"] or len(self.frames) != row["confirmed_swaps"]
                or self.frames != sorted(set(self.frames)) or self.frames[-1] != self.finish):
            raise ValueError(f"Missing {role} win or incorrect move count")
        index = (game / "pictures.json").read_bytes()
        self.camera_hash = sha256(index).hexdigest()
        self.shots = {round(t * FPS): game / "pictures" / (key + ".jpg")
                      for packet in json.loads(index) for t, key in packet["recent"]}
        if self.shots[4].stem != row["first_picture"] or len(self.shots) != row["camera_frames"]:
            raise ValueError(f"Different opening or frame count for {role}")


def first_split(left, right):
    for a, b in zip(left.moves, right.moves):
        if a["after"] == b["after"]:
            continue
        tick = a["action_frame"]
        if (tick != b["action_frame"] or a["before"] != b["before"]
                or left.shots[tick].stem != right.shots[tick].stem):
            return None
        # Each tile moves into the old gap, leaving the new gap at its source.
        cells = [move["after"].index(0) for move in (a, b)]
        return dict(frame=tick, cells=cells, tiles=[a["before"][i] for i in cells])
    return None


def load_pair(root, case, trace_path):
    result = read(root / case / "result.json")
    trace = read(trace_path)
    if (result["case"] != case or (result["columns"], result["rows"]) != (4, 4)
            or not result["identical_opening"]
            or not result["scored_from_original_pictures"] or not result["passed"]
            or trace["matching_decisions"] != result["runs"]["trial"]["turns"]):
        raise ValueError("Use a completely scored pair and its verified trial replay")
    left, right = (Camera(root, case, role, result["runs"][role]) for role in ("selected", "trial"))
    checks = trace["comparisons"]
    for step in checks:
        tick = step["frame"]
        index = bisect_right(right.frames, tick)
        if (right.shots[tick].stem != step["picture"] or index >= len(right.moves)
                or right.moves[index]["before"] != step["board"]):
            raise ValueError("Route check differs from the trial camera or pictured board")
    revision = next((c for c in checks if c["new_moves"] < c["old_moves"]), None)
    receipt = dict(case=case, shuffle=result["shuffle"], first_check=checks[0] if checks else None,
                   revision=revision, split=first_split(left, right),
                   moves=[len(c.frames) for c in (left, right)],
                   won_s=[c.finish / FPS for c in (left, right)],
                   notebooks=[left.notebook, right.notebook],
                   camera_sha256=[left.camera_hash, right.camera_hash],
                   result_sha256=sha256((root / case / "result.json").read_bytes()).hexdigest(),
                   trace_sha256=sha256(trace_path.read_bytes()).hexdigest())
    return (left, right), receipt


def summary(receipt):
    left, right = receipt["moves"]
    first, second = receipt["won_s"]
    if left == right:
        title = f"Both players used {left} slides."
    else:
        word = "fewer" if left > right else "more"
        count = abs(left - right)
        title = f"The new player used {count} {word} {'slide' if count == 1 else 'slides'}."
    if first == second:
        return title, f"Both solved the puzzle in {first:.1f} seconds."
    when = "sooner" if first > second else "later"
    return title, f"The new player finished {abs(first - second):.1f} seconds {when}."


def timeline(cameras, receipt):
    """Each cut is one game tick, playback rate, hold length, copy and optional marked cells."""
    first, last = sorted(c.finish for c in cameras)
    intro = ("Can I solve this in fewer moves?",
             "Put the tiles in order from 1 to 15. The empty space goes in the bottom right.")
    yield 4, 0, 52, intro, None
    pauses = []
    change = receipt["revision"]
    if change:
        old, new = change["old_moves"], change["new_moves"]
        copy = (f"The new search cut the plan from {old} slides to {new}.",
                "It checked the entire shorter route before sending the next arrow.")
        pauses.append((change["frame"], copy, None))
    split = receipt["split"]
    if split:
        a, b = split["tiles"]
        copy = ("Watch which tile moves next.",
                f"The current player slides {a} into the gap. The new player picks {b}.")
        pauses.append((split["frame"], copy, split["cells"]))
    play = ("The race to put 15 tiles in order", "A slide counts once the camera confirms the move.")
    tick = 4
    for stop, copy, cells in sorted(pauses, key=lambda p: p[0]):
        for t in range(tick, stop, 2):
            yield t, 2, 1, intro if tick == 4 else play, None
        yield stop, 0, 64, copy, cells
        tick = stop
    slow = max(tick, first - FPS)
    for t in range(tick, slow, 2):
        yield t, 2, 1, play, None
    for t in range(slow, last):
        yield t, 1, 1, play, None
    yield last, 0, 80, summary(receipt), None


def highlight(draw, x, y, cell, color):
    left = x + round((4 + 48 * (cell % 4)) * SIZE / 200)
    top = y + round((4 + 48 * (cell // 4)) * SIZE / 200)
    side = round(48 * SIZE / 200)
    draw.rectangle((left, top, left + side, top + side), outline=BG, width=13)
    draw.rectangle((left + 3, top + 3, left + side - 3, top + side - 3), outline=color, width=7)


def picture(cameras, tick, rate, copy, cells):
    frame = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(frame)
    draw.text((56, 24), "SDCP    /    FIFTEEN", font=font(23), fill=MINT, anchor="lt")
    speed = {0: "PAUSED", 1: "REAL TIME", 2: "2× REPLAY"}[rate]
    draw.text((1384, 24), f"GAME CLOCK    {tick / FPS:.2f} s      /      {speed}",
              font=font(23), fill=MUTED, anchor="rt")
    draw.line((56, 65, 1384, 65), fill=RULE, width=2)
    title, subtitle = copy
    draw.text((54, 89), title, font=font(49), fill=WHITE, anchor="lt")
    draw.text((56, 157), subtitle, font=font(30, False), fill=MUTED, anchor="lt")
    end = max(c.finish for c in cameras)
    for i, cam in enumerate(cameras):
        center = (378, 1062)[i]
        color = (GOLD, MINT)[i]
        name = ("Current player", "New search")[i]
        x0, x1 = center - 322, center + 322
        draw.rounded_rectangle((x0, 220, x1, 861), 20, fill=PANEL)
        draw.text((center, 259), name, font=font(34), fill=color, anchor="mm")
        x, y = center - SIZE // 2, 295
        frame.paste(board(cam.shots[tick]), (x, y))
        if cells:
            highlight(draw, x, y, cells[i], color)
        count = bisect_right(cam.frames, tick)
        label = f"{count} {'slide' if count == 1 else 'slides'}"
        draw.text((x, 813), label, font=font(32), fill=WHITE, anchor="lm")
        if tick >= cam.finish:
            draw.text((x + SIZE, 813), f"Solved in {cam.finish / FPS:.1f} s",
                      font=font(29), fill=color, anchor="rm")
        draw.line((x0, 882, x1, 882), width=6, fill=RULE)
        draw.line((x0, 882, x0 + round((x1 - x0) * min(tick, cam.finish) / end), 882),
                  width=6, fill=color)
    return frame


def render(root, case, output):
    cameras, receipt = load_pair(root, case, root / case / "trace.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(output)]
    frames = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for tick, rate, repeat, copy, cells in timeline(cameras, receipt):
            pixels = picture(cameras, tick, rate, copy, cells).tobytes()
            for _ in range(repeat):
                encoder.stdin.write(pixels)
            frames += repeat
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Fifteen replay encoding failed")
    return dict(receipt, frames=frames, fps=FPS, seconds=frames / FPS, width=WIDTH, height=HEIGHT,
                sha256=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case")
    parser.add_argument("output", type=Path)
    print(json.dumps(render(**vars(parser.parse_args())), indent=2))
