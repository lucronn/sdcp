"""Make a synchronized comparison from the actual 20 Hz practice cameras.

python -I -B film.py LAB SITE_FONTS shots.mp4

LAB must contain freeze.json, comparison.json and the extracted camera archive.
Crosshairs use recorded click requests. The counters use visible lamp changes.
"""
from argparse import ArgumentParser, RawDescriptionHelpFormatter
from hashlib import sha256
from io import BytesIO
import json
from math import dist
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageFont


FREEZE = "f971f83e3508350d755d6a70d4eaf5e4cec5c9525ab223a84508e5e7c0a04947"
FPS = 20
SIZE = (1400, 884)
INK, TEXT, BLUE = "#142846", "#425672", "#2051bf"
RETICLE = "#71ebff"
SIDES = {"parent": (40, "Previous player", INK), "trial": (720, "Revised player", BLUE)}


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError("Different camera or experiment: " + str(path))
    return data


def decode(data):
    with Image.open(BytesIO(data)) as image:
        assert image.size == (640, 400)
        return image.convert("RGB")


def lamps(image):
    if image.getpixel((8, 8))[1] > 40:
        return ""
    lights = []
    for i in range(14):
        r, g, b = image.getpixel((60 + 40 * i, 32))
        if min(r, g, b) > 220:
            lights.append("H")
        elif r > 200 and g > 150 and b < 120:
            lights.append("M")
        elif r > 180 and g < 130 and b > 150:
            lights.append("F")
        else:
            assert max(r, g, b) < 150
            lights.append(".")
    state = "".join(lights).rstrip(".")
    assert "." not in state
    return state


def camera(folder, card, case, notebook):
    evidence = card["evidence"]
    packets = json.loads(checked(folder / "pictures.json", evidence["pictures.json"]))
    turns = list(map(json.loads, checked(folder / "turns.jsonl", evidence["turns.jsonl"]).splitlines()))
    assert notebook == card["notebook"] and card["seed"] == case["seed"]
    assert len(packets) == len(turns) == card["steps"] == 149 and card["receipts"] == 148
    assert packets[0]["info"]["controls"] == case["controls"]
    pictures, frames, lights = {}, {}, {}
    for turn, packet in zip(turns, packets, strict=True):
        tick = len(frames) + 4
        assert packet["frame"] == turn["frame"] == tick
        assert packet["seconds"] == turn["seconds"] == tick / FPS and len(packet["recent"]) == 4
        for seconds, key in packet["recent"]:
            frame = len(frames) + 1
            assert seconds == frame / FPS and len(key) == 64 and key.isalnum()
            if key not in pictures:
                data = checked(folder / "pictures" / (key + ".jpg"), key)
                pictures[key] = data, lamps(decode(data))
            frames[frame], lights[frame] = pictures[key]
            assert lights[frame].startswith(lights.get(frame - 1, ""))
        assert packet["recent"][-1][1] == turn["image_sha256"] == packet["image"]
    assert len(frames) == card["pictures"] == 596
    assert packets[0]["recent"][0][1] == card["first"]
    assert lights[596] == card["lamps"] and lights[596].count("H") == card["verified"]

    opening = card["opening"]
    if opening:
        tick = opening["first_play_frame"]
        assert sha256(frames[tick]).hexdigest() == opening["first_play_picture"]
        assert decode(frames[tick - 1]).getpixel((8, 8))[1] > 40 >= decode(frames[tick]).getpixel((8, 8))[1]
    events = ([opening] if opening else []) + card["shots"]
    clicks = [row for row in turns if row["tool"] == "click"]
    assert all(row["tool"] in ("skip", "click") for row in turns)
    for event, click in zip(events, clicks, strict=True):
        tick = event["request"]
        assert tick == click["frame"] and event["point"] == [click["params"]["x"], click["params"]["y"]]
        ack = turns[tick // 4]["previous"]
        assert ack["ok"] and ack["tool"] == "click" and ack["frame"] == event["applied"]
        assert tick < ack["run_frame"] <= ack["received_frame"] <= ack["frame"] == tick + 4
        assert event["run_frame"] == ack["run_frame"] and event["received_frame"] == ack["received_frame"]
        assert not any(ack.get(k) for k in ("notice", "dropped", "replaced", "error", "refused"))
    for shot in card["shots"]:
        first = shot["first_lit"]
        assert shot["applied"] <= first and len(lights[first - 1]) < shot["lane"] == len(lights[first])
        assert sha256(frames[first - 1]).hexdigest() == shot["before"]
        assert sha256(frames[first]).hexdigest() == shot["picture"]
        assert shot["verified"] == (lights[first][-1] == "H")
    return frames, lights, events


def cursor(image, event):
    x, y = event["point"]
    draw = ImageDraw.Draw(image)
    if "first_play_frame" in event:
        # Leave the button label legible inside the click marker.
        draw.ellipse((x - 58, y - 58, x + 58, y + 58), outline=RETICLE, width=4)
        return
    for color, weight in ((INK, 5), (RETICLE, 3)):
        draw.ellipse((x - 17, y - 17, x + 17, y + 17), outline=color, width=weight)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            draw.line((x + dx * 10, y + dy * 10, x + dx * 26, y + dy * 26), color, width=weight)
    draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill="white")


def label(image, font, x, y, text, color):
    draw = ImageDraw.Draw(image)
    side = 1 if x <= image.width // 2 else -1
    draw.line((x + side * 34, y, x + side * 62, y), color, width=2)
    anchor = "lm" if side > 0 else "rm"
    draw.text((x + side * 72, y), text, font=font, anchor=anchor, fill=color)


def annotate(image, font, role, shot):
    # Mark the opening comparison only after seeing green at the center of
    # the larger object. The click point comes from the recorded decision.
    red, green, _ = image.split()
    mask = ImageChops.subtract(green, red).point([0] * 105 + [255] * 151)
    x0, y0, x1, y1 = mask.getbbox()
    assert 20 < x1 - x0 < 30 and 20 < y1 - y0 < 30
    x, y = (x0 + x1) // 2, (y0 + y1) // 2
    assert all(image.getpixel((x + dx, y))[0] > 170 for dx in (-20, 20))
    label(image, font, x, y, "Blocked", "#ffd87a")
    if role == "trial":
        point = shot["point"]
        assert abs(y - point[1]) > 100
        top = 210 if y < 210 else 48
        bottom = 400 if y < 210 else 210
        field = ImageChops.subtract(red, green).crop((0, top, 640, bottom))
        x0, y0, x1, y1 = field.point([0] * 105 + [255] * 151).getbbox()
        center = ((x0 + x1) / 2, top + (y0 + y1) / 2)
        assert 27 <= x1 - x0 <= 33 and dist(shot["center"], center) < 2
        label(image, font, *point, "Aim point", RETICLE)


def timeline(name, pair):
    # Every request lies on the 4-frame grid. Show every frame from request
    # through confirmation. After the first chance trim only the waiting time.
    trial = pair["trial"]
    first = trial["shots"][0]
    holds = {trial["opening"]["request"]: 16 if name == "icon" else 38,
             first["request"]: 56 if name == "icon" else 17,
             first["first_lit"]: 24, 596: 43}
    action = {frame for role in SIDES for shot in pair[role]["shots"]
              for frame in range(shot["request"], shot["first_lit"] + 1)}
    for tick in range(1, 597):
        if tick > 44 and tick % 4 and tick not in action:
            continue
        if name == "icon" and first["request"] < tick < first["first_lit"]:
            yield tick, "¼× speed", 4
            continue
        if tick == 596:
            caption = "Final frame"
        elif tick in holds:
            caption = "Paused"
        else:
            caption = "Real time" if tick <= 44 else "Waits at 4×"
        yield tick, caption, holds.get(tick, 1)


def summary(lights, card, tick):
    if not card["opening"]:
        return "Waiting at the start"
    if tick < card["opening"]["first_play_frame"]:
        return "Starting" if tick >= card["opening"]["request"] else "Start screen"
    shots = sum(event["request"] <= tick for event in card["shots"])
    words = [f"{shots} shot" + ("" if shots == 1 else "s")]
    if tick < 596 and any(e["request"] <= tick < e["first_lit"] for e in card["shots"]):
        words.append("Click sent")
    else:
        words.append(f"{lights.count('F')} green hits")
    return "   ·   ".join(words)


def explanation(name, tick, pair):
    shot = pair["trial"]["shots"][0]
    if tick == 596:
        if not pair["parent"]["opening"]:
            return "The previous player spent the full game on the start screen."
        old = pair["parent"]["blocked_hits"]
        new = pair["trial"]["blocked_hits"]
        return f"With green in the way, the previous player scored {old} hits. The revision scored {new}."
    if name == "word" and not pair["parent"]["opening"]:
        if tick <= shot["request"]:
            return "The previous player stays on this screen. The revised player clicks Start."
        return "The previous player is still waiting. Each white light confirms a hit."
    if tick < shot["request"]:
        return "The green center blocks the larger target. The smaller one is clear."
    if tick < shot["first_lit"]:
        assert shot["verified"] and shot["target"] == "small" and shot["blocked"]
        assert shot["lane"] == 1 and all(s["lane"] > 1 for s in pair["parent"]["shots"])
        lead = dist(shot["center"], shot["point"])
        assert dist(shot["last_center"], shot["point"]) < lead
        return f"The left player skips. The right player aims {lead:.0f} pixels ahead of the smaller target."
    if tick <= 44:
        return "The first white light confirms the hit. Yellow means a missed chance."
    return "The crosshair marks the click. White means a hit. Yellow means a miss."


def chapter(lab, fonts, plan, report, name):
    case, pair = plan["cases"][name], report["games"][name]
    sides = {}
    for role in SIDES:
        folder = lab / "pairs" / f"{name}-{role}" / "game"
        sides[role] = camera(folder, pair[role], case, plan["notebooks"][role])
    assert sides["parent"][0][1] == sides["trial"][0][1]
    first = pair["trial"]["shots"][0]
    title = "When the larger target is blocked" if name == "icon" else "Same game, different start button"
    instructions = ("Hit red targets. Avoid green. Both players get 14 chances." if name == "icon"
                    else "Click Start to begin. Then hit red targets and avoid green.")
    for tick, pace, repeat in timeline(name, pair):
        page = Image.new("RGB", SIZE, "#f4f7fb")
        draw = ImageDraw.Draw(page)
        draw.text((40, 50), "SDCP   /   KAGGLE PRACTICE", font=fonts["small"], fill=BLUE, anchor="ls")
        draw.text((1360, 50), f"GAME TIME   {tick / FPS:.2f} s     /     {pace.upper()}",
                  font=fonts["small"], fill=TEXT, anchor="rs")
        draw.text((40, 127), title, font=fonts["title"], fill=INK, anchor="ls")
        draw.text((40, 181), instructions, font=fonts["copy"], fill=TEXT, anchor="ls")
        for role, (x, who, color) in SIDES.items():
            frames, lights, events = sides[role]
            face = decode(frames[tick])
            if name == "icon" and tick == first["request"]:
                assert frames[tick] == sides["trial"][0][tick]
                annotate(face, fonts["label"], role, first)
            for event in events:
                stop = event.get("first_lit", event.get("first_play_frame"))
                if event["request"] <= tick < stop:
                    cursor(face, event)
            draw.text((x, 254), who, font=fonts["name"], fill=color, anchor="ls")
            page.paste(face, (x, 280))
            score = lights[tick].count("H")
            draw.text((x, 747), f"{score} / 14 hits", font=fonts["score"], fill=color, anchor="ls")
            detail = summary(lights[tick], pair[role], tick)
            assert fonts["detail"].getlength(detail) < 370
            draw.text((x + 640, 747), detail, font=fonts["detail"], fill=TEXT, anchor="rs")
        draw.line((40, 784, 1360, 784), fill="#c5cfdf", width=2)
        caption = explanation(name, tick, pair)
        assert fonts["copy"].getlength(caption) < SIZE[0] - 80
        draw.text((40, 843), caption, font=fonts["copy"], fill=INK, anchor="ls")
        yield page.tobytes(), repeat


def typefaces(fonts):
    faces = {"small": ("barlow-semibold", 27), "title": ("dm-sans-bold", 57),
             "name": ("dm-sans-bold", 37), "copy": ("dm-sans", 33),
             "label": ("dm-sans-bold", 24), "detail": ("dm-sans", 27),
             "score": ("dm-sans-bold", 43)}
    return {key: ImageFont.truetype(str(fonts / (family + ".ttf")), size)
            for key, (family, size) in faces.items()}


def render(lab, fonts, output):
    plan = json.loads(checked(lab / "freeze.json", FREEZE))
    report = json.loads((lab / "comparison.json").read_bytes())
    assert report["passed"] and report["freeze_sha256"] == FREEZE
    assert set(plan["cases"]) == set(report["games"]) == {"icon", "word"}
    styles = typefaces(fonts)
    total, starts = 0, {}
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "shots.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for name in ("icon", "word"):
                starts[name] = total / FPS
                for frame, repeat in chapter(lab, styles, plan, report, name):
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
