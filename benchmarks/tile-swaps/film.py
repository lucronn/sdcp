"""Compare both players on the same two 30-second browser games.

python -I -B film.py LAB SITE_FONTS swaps.mp4

LAB contains freeze.json, comparison.json and the extracted camera archive.
The boards are crops of the original JPEGs. Arrows link recorded endpoints.
Dots follow the input program. Visible counters confirm swaps.
"""

from argparse import ArgumentParser, RawDescriptionHelpFormatter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


FREEZE = "212bdf8a69752a209a008442c6a5be5db5c740185522fde453fd22f96c499d7d"
FPS, END = 20, 596
SIZE = (1200, 1140)
INK, MUTED, BLUE = "#152943", "#41566e", "#194dc4"
SIDES = {"parent": (32, "Previous player", INK), "trial": (616, "Revised player", BLUE)}
BOARD = 552


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError("Different camera or experiment: " + str(path))
    return data


def decode(data):
    with Image.open(BytesIO(data)) as image:
        assert image.size == (640, 400)
        return image.convert("RGB")


def camera(folder, card, case, notebook, judge):
    evidence = card["evidence"]
    packets = json.loads(checked(folder / "pictures.json", evidence["pictures.json"]))
    turns = list(map(json.loads, checked(folder / "turns.jsonl", evidence["turns.jsonl"]).splitlines()))
    raw = checked(folder / "camera-requests.jsonl", evidence["camera-requests.jsonl"])
    requests = list(map(json.loads, raw.splitlines()))
    assert notebook == card["notebook"] and card["seed"] == case["seed"]
    assert len(packets) == len(turns) == card["steps"] == 149 and card["receipts"] == 148
    assert packets[0]["info"]["controls"] == case["controls"]
    assert card["first"] == packets[0]["recent"][0][1]
    pictures, frames, readings, pointers = {}, {}, {}, {}
    for turn, packet, request in zip(turns, packets, requests, strict=True):
        tick = len(frames) + 4
        assert packet["frame"] == turn["frame"] == request["frame"] == tick
        assert packet["seconds"] == turn["seconds"] == tick / FPS and len(packet["recent"]) == 4
        assert packet["recent"][-1][1] == turn["image_sha256"] == packet["image"]
        for seconds, key in packet["recent"]:
            frame = len(frames) + 1
            assert seconds == frame / FPS and len(key) == 64 and key.isalnum()
            if key not in pictures:
                data = checked(folder / "pictures" / (key + ".jpg"), key)
                scene = judge["photograph"](data, case["grid"])
                pictures[key] = data, dict(scene, picture=key)
            frames[frame], readings[frame] = pictures[key]

        # The next observation carries the request's acknowledgment and
        # pointer program. Trace its actual steps, including the drag hold.
        if turn["tool"] != "skip":
            assert turn["tool"] == case["controls"].split()[0].lower()
            fields = requests[tick // 4]["fields"]
            ack = fields["last_action"]
            assert ack == turns[tick // 4]["previous"] and ack["ok"] and ack["tool"] == turn["tool"]
            assert tick < ack["run_frame"] <= ack["received_frame"] <= ack["frame"] == tick + 4
            program = fields["program"]
            assert program[0]["start_frame"] == ack["frame"] and not program[-1]["buttons"]
            turn["delivery"] = dict(applied=ack["frame"], release=program[-1]["start_frame"], program=program)
            for step in program[:-1]:
                assert step["buttons"] == ["left"]
                for frame in range(step["start_frame"], step["end_frame"]):
                    pointers[frame] = (step["x"], step["y"])

    assert len(frames) == card["pictures"] == END
    result = judge["results"](turns, readings, case["grid"])
    assert all(card[k] == value for k, value in result.items()) and not card["invalid"]
    assert result["optimal"] == result["verified"]
    return frames, pointers


def typefaces(fonts):
    faces = {"small": ("barlow-semibold", 34), "title": ("dm-sans-bold", 64),
             "name": ("dm-sans-bold", 45), "score": ("dm-sans-bold", 48),
             "lead": ("dm-sans-bold", 50), "copy": ("dm-sans", 42)}
    return {key: ImageFont.truetype(str(fonts / (family + ".ttf")), size)
            for key, (family, size) in faces.items()}


def arrow(draw, start, end):
    # Give the direction marker a dark edge so it survives light tiles.
    x, y = start
    u, v = end
    dx, dy = (u - x) * .22, (v - y) * .22
    head = [(u - dx - dy, v - dy + dx), end, (u - dx + dy, v - dy - dx)]
    for color, width in ((INK, 16), ("white", 8)):
        draw.line((start, end), fill=color, width=width)
        draw.line(head, fill=color, width=width, joint="curve")


def board(data, crop, swap, pointer):
    image = decode(data).crop(crop).resize((BOARD, BOARD), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(image)

    def project(point):
        return tuple(round((point[i] - crop[i]) * BOARD / (crop[i + 2] - crop[i])) for i in (0, 1))

    if swap:
        arrow(draw, project(swap["point"]), project(swap["target"]))
    if pointer:
        x, y = project(pointer)
        draw.ellipse((x - 18, y - 18, x + 18, y + 18), fill="white", outline=INK, width=5)
        draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=BLUE)
    return image


def page(styles, title, caption, tick, pace, panels):
    canvas = Image.new("RGB", SIZE, "#f5f8fc")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, face, color, anchor="ms", width=1136):
        font = styles[face]
        assert font.getlength(text) <= width, text
        draw.text((x, y), text, font=font, fill=color, anchor=anchor)

    label(32, 55, "SDCP   /   KAGGLE PRACTICE", "small", BLUE, "ls")
    label(1168, 55, f"{tick / FPS:.2f} s    /    {pace}", "small", MUTED, "rs")
    label(600, 143, title, "title", INK)
    for role, (x, who, color) in SIDES.items():
        image, swaps, tiles = panels[role]
        center = x + BOARD // 2
        label(center, 221, who, "name", color, width=BOARD)
        canvas.paste(image, (x, 249))
        unit = "swap" if swaps == 1 else "swaps"
        label(center, 871, f"{swaps} {unit}  ·  {tiles} tiles", "score", color, width=BOARD)
    draw.rectangle((32, 918, 1168, 925), fill="#cfd9e6")
    draw.rectangle((32, 918, 32 + round(1136 * tick / END), 925), fill=BLUE)
    lead, detail = caption
    label(600, 1006, lead, "lead", INK)
    label(600, 1076, detail, "copy", MUTED)
    return canvas


def timeline(name, swaps):
    """Keep the complete first gesture. Then sample each 150 ms interval,
    preferring a flash in that interval so even a brief match stays visible.
    """
    first = swaps[0]
    if name == "click":
        holds = {1: 40, first["request"]: 27, first["selected"]: 37,
                 first["second_request"]: 40, first["first_lit"]: 34, first["settled"]: 29}
    else:
        holds = {1: 32, first["request"]: 29, first["first_lit"]: 34}
    for tick in range(1, first["settled"] + 1):
        if name == "click" and tick == first["request"]:
            for step in range(10):
                yield tick, "SLOW REPLAY", 1, step / 10
        dragging = name == "drag" and first["applied"] <= tick < first["release"]
        close = name == "click" and tick >= first["request"]
        yield tick, "SLOW REPLAY", holds.get(tick, 4 if dragging else 1), int(close)
    if name == "click":
        for step in reversed(range(10)):
            yield first["settled"], "SLOW REPLAY", 1, step / 10
    flashes = {s["first_lit"] for s in swaps}
    for tick in range(first["settled"] + 1, END, 3):
        times = range(tick, min(tick + 3, END))
        yield next((t for t in times if t in flashes), tick), "3× SPEED", 1, 0
    yield END, "LAST FRAME", 38 if name == "click" else 54, 0


def closeup(first, tick):
    if tick < first["selected"]:
        return "The revised player picks yellow.", "Look at the two green tiles above it."
    if tick < first["second_request"]:
        return "The white edge confirms the first click.", "Now the player can click the green tile beside it."
    if tick < first["first_lit"]:
        return "Green moves left. Yellow moves right.", "Each color will form a column of three."
    if tick < first["settled"]:
        return "One swap clears six tiles.", "Both columns flash white together."
    return "Fresh tiles fill the gaps.", "The player waits for the board to settle."


def opening(name, first, grid, frames, judge):
    """Check the exact colors, gesture and white flash named in the captions."""
    tiles = judge["photograph"](frames[first["request"]], grid)["tiles"]
    flash = judge["photograph"](frames[first["first_lit"]], grid)["tiles"]
    start = judge["cell"](first["point"], grid)
    end = judge["cell"](first["target"], grid)
    if name == "click":
        assert (grid["cols"], grid["rows"]) == (8, 8)
        assert (start, end) == (35, 36) and first["selected"] < first["second_request"]
        greens, yellows = [19, 27, 36], [28, 35, 44]
        assert all(tiles[i] == 1 for i in greens) and all(tiles[i] == 3 for i in yellows)
        clearing = set(greens + yellows)
    else:
        assert (grid["cols"], grid["rows"]) == (7, 6)
        assert (start, end) == (25, 32) and tiles[end] == 5
        assert all(tiles[i] == 0 for i in (25, 30, 31, 33, 34))
        clearing = set(range(30, 35))
    assert clearing == {i for i, value in enumerate(flash) if value is None}


def caption(name, first, tick, games):
    if tick == END:
        if name == "click":
            result = games[name]["trial"]
            return (f"Two clicks per swap. {result['cleared']} tiles cleared.",
                    "The previous player spent all 30 seconds waiting.")
        swaps = sum(pair["trial"]["verified"] for pair in games.values())
        tiles = sum(pair["trial"]["cleared"] for pair in games.values())
        return (f"{swaps} swaps across both games.",
                f"The revised player cleared {tiles} tiles with zero errors.")
    if name == "click":
        if tick < first["request"]:
            return "Both players have 30 seconds.", "Line up at least three of one color across or down."
        if tick <= first["settled"]:
            return closeup(first, tick)
        if tick < END // 2:
            return "The previous player waits.", "The revised player checks all 112 neighboring pairs."
        return "It picks the swap that clears the most.", "A tile where two lines meet counts once."
    if tick < first["request"]:
        return "Now the board has six rows.", "Hold a tile and drag it onto a neighbor."
    if tick < first["first_lit"]:
        return "Drag red down onto orange.", "That fills the gap between four red tiles."
    if tick <= first["settled"]:
        return "That makes a row of five.", "All five red tiles flash white on release."
    if tick < END // 2:
        return "The dot follows the drag.", "The player waits for the drop and the new tiles."
    return "This board has 71 neighboring pairs.", "Every drag clears as many tiles as the board allows."


def chapter(lab, styles, plan, report, name, judge):
    case = plan["cases"][name]
    pair = report["games"][name]
    sides = {}
    for role in SIDES:
        folder = lab / "pairs" / f"{name}-{role}" / "game"
        sides[role] = camera(folder, pair[role], case, plan["notebooks"][role], judge)
    assert sides["parent"][0][1] == sides["trial"][0][1]
    assert pair["parent"]["calls"] == {"skip": 149}
    swaps = pair["trial"]["swaps"]
    first = swaps[0]
    opening(name, first, case["grid"], sides["trial"][0], judge)
    full = (128, 8, 512, 392)
    detail = (232, 112, 408, 288)  # The four central rows and columns of the click game.
    for tick, pace, repeat, zoom in timeline(name, swaps):
        title = "Click two tiles to make a line" if name == "click" else "Drag to make a line"
        crop = tuple(round(a + (b - a) * zoom) for a, b in zip(full, detail))
        if name == "click" and first["request"] <= tick <= first["settled"]:
            title = "The first swap, up close"
        panels = {}
        for role in SIDES:
            frames, pointers = sides[role]
            moves = pair[role]["swaps"]
            matched = [s for s in moves if s["first_lit"] <= tick]
            pending = next((s for s in moves if s["request"] <= tick < s["first_lit"]), None)
            image = board(frames[tick], crop, pending, pointers.get(tick))
            panels[role] = image, len(matched), sum(s["cleared"] for s in matched)
        text = caption(name, first, tick, report["games"])
        yield page(styles, title, text, tick, pace, panels).tobytes(), repeat


def render(lab, fonts, output):
    plan = json.loads(checked(lab / "freeze.json", FREEZE))
    report = json.loads((lab / "comparison.json").read_bytes())
    assert report["passed"] and report["freeze_sha256"] == FREEZE
    assert set(plan["cases"]) == set(report["games"]) == {"click", "drag"}
    source = Path(__file__).with_name("compare.py")
    checked(source, plan["judge"])
    judge = run_path(str(source))
    styles = typefaces(fonts)
    total, starts = 0, {}
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "swaps.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for name in ("click", "drag"):
                starts[name] = total / FPS
                for frame, repeat in chapter(lab, styles, plan, report, name, judge):
                    for _ in range(repeat):
                        encoder.stdin.write(frame)
                    total += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=total, seconds=total / FPS, starts=starts, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for arg in ("lab", "fonts", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.fonts, args.output)))
