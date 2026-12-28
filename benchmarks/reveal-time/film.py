"""Compare the long Minesweeper pair on one game clock.

python3 -I -B film.py LAB SITE_FONTS reveal.mp4

LAB contains freeze.json, comparison.json and the retained pairs/long-{parent,trial}
folders. SITE_FONTS is the public site's fonts directory. Requires Pillow and FFmpeg
with libx264. The blue outlines mark the recorded click coordinates in the timing
example. The two boards use the same camera tick, including on every held frame.
"""
from argparse import ArgumentParser, RawDescriptionHelpFormatter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


FREEZE = "ea9a1fe02e198ff301c6712045797899a21cd796d756a3db8b03cd14f09de996"
FPS = 20
SIZE = (1038, 836)
LEFT = {"parent": 40, "trial": 539}
TITLES = {"parent": "Earlier player", "trial": "Revised player"}
TOP, BOTTOM = 110, 668
CAMERA_Y = 164
INK, SUB, BLUE, RULE = "#172e47", "#425b72", "#174dc9", "#cbd6e1"
LICENSE = """MIT License

Copyright (c) 2020 Faisal Akhtar

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""


def checked(path, expected):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == expected
    return data


def camera(folder, card):
    pictures = json.loads(checked(folder / "pictures.json", card["evidence"]["pictures.json"]))
    ledger = checked(folder / "turns.jsonl", card["evidence"]["turns.jsonl"])
    rows = list(map(json.loads, ledger.splitlines()))
    frames, turns = {}, {}
    assert card["steps"] == 274 and card["pictures"] == 1096 and card["receipts"] == 273
    for frame, packet, row in zip(range(4, 1100, 4), pictures, rows, strict=True):
        assert row["frame"] == packet["frame"] == frame
        assert row["image_sha256"] == packet["image"] == packet["recent"][-1][1]
        for t, (seconds, key) in zip(range(frame - 3, frame + 1), packet["recent"], strict=True):
            assert seconds == t / FPS
            frames[t] = key
        if frame > 4:
            ack = row["previous"]
            assert ack["ok"] and ack["tool"] == turns[frame - 4]["tool"] and ack["frame"] == frame
            assert not any(ack.get(k) for k in ("error", "notice", "dropped", "replaced"))
        turns[frame] = row
    outcome = card["outcome"]
    assert frames[1] == card["first"] and frames[outcome["first_board"]] == outcome["opening"]
    assert outcome["terminal"]["heading"] == "win" and outcome["revealed"] == 80 and outcome["flags"] == 20
    assert outcome["terminal"]["picture"] == frames[outcome["terminal"]["frame"]]
    actions = outcome["actions"]
    assert len(actions) == outcome["verified"] and actions[19]["frame"] == outcome["twentieth"]
    for action in actions:
        request, tick = action["request"], action["frame"]
        turn = turns[request]
        assert turn["tool"] == "click" and action["kind"] == "reveal"
        assert (turn["params"]["x"], turn["params"]["y"]) == (action["x"], action["y"])
        assert frames[request] == action["before"] and frames[tick] == action["after"]
        assert tick > request and frames[tick + 1] == action["confirmed"]
    return dict(folder=folder, frames=frames, turns=turns, actions=actions,
                twentieth=outcome["twentieth"], finish=outcome["terminal"]["frame"],
                safe_at_20=outcome["revealed_20s"])


def example(earlier, revised):
    """Find the same confirmed clue and next target, with one decision saved."""
    for i, (old, new) in enumerate(zip(earlier["actions"][:-1], revised["actions"][:-1])):
        start = old["request"]
        if start != new["request"] or not new["single_open"] or new["matching_jpegs"] < 3:
            continue
        if old["next_request"] != start + 12 or new["next_request"] != start + 8:
            continue
        following = earlier["actions"][i + 1]
        other = revised["actions"][i + 1]
        if following["request"] != start + 12 or other["request"] != start + 8:
            continue
        if old["square"] != new["square"] or following["square"] != other["square"]:
            continue
        assert old["after"] == new["after"] == following["before"] == other["before"]
        assert all(revised["frames"][t] == new["after"] for t in range(start + 6, start + 9))
        assert earlier["turns"][start + 8]["tool"] == "skip"
        assert all(c["turns"][start + 4]["tool"] == "skip" for c in (earlier, revised))
        return dict(start=start, clue=new, target=other)
    raise ValueError("No matched isolated reveal and follow-up click")


def load(lab):
    plan = json.loads(checked(lab / "freeze.json", FREEZE))
    report = json.loads((lab / "comparison.json").read_bytes())
    assert report["passed"] and report["freeze_sha256"] == FREEZE
    pair = report["games"]["long"]
    assert pair["passed"] and all(pair["gates"].values())
    cameras = {}
    for role in LEFT:
        card = pair[role]
        assert card["notebook"] == plan["notebooks"][role]
        assert card["seed"] == plan["cases"]["long"]["seed"]
        cameras[role] = camera(lab / "pairs" / ("long-" + role), card)
    earlier, revised = cameras.values()
    assert earlier["frames"][1] == revised["frames"][1]
    assert earlier["finish"] > revised["finish"] and earlier["twentieth"] > revised["twentieth"]
    targets = [[r["params"] for r in c["turns"].values() if r["tool"] == "click"] for c in cameras.values()]
    assert targets[0] == targets[1] and len(targets[0]) == pair["prefix"]
    assert [a["square"] for a in earlier["actions"]] == [a["square"] for a in revised["actions"]]
    return cameras, example(earlier, revised)


@lru_cache(maxsize=8)
def picture(folder, key):
    raw = checked(folder / "pictures" / (key + ".jpg"), key)
    with Image.open(BytesIO(raw)) as original:
        assert original.size == (459, 773)
        return original.crop((0, TOP, 459, BOTTOM)).convert("RGB")


def timeline(cameras, demo):
    """Show the timing example at normal speed, then race with four camera ticks per frame."""
    earlier, revised = cameras.values()
    start = demo["start"]
    intro = "Both players start on the same board."
    yield 1, 30, intro, None
    for tick in range(2, start):
        yield tick, 1, intro, None
    for tick in range(start, start + 8):
        yield tick, 22 if tick == start else 1, "Both players click the marked square.", "clue"
    for tick in range(start + 8, start + 12):
        yield tick, 40 if tick == start + 8 else 1, "Three matching pictures confirm the new clue.", "early"
    yield start + 12, 42, "The revised player clicks the next square 0.2 seconds sooner.", "late"
    gap = (earlier["twentieth"] - revised["twentieth"]) / FPS
    lead = (earlier["finish"] - revised["finish"]) / FPS
    stops = [
        (revised["twentieth"], 22, "The revised player reaches 20 safe clicks."),
        (earlier["twentieth"], 38, f"The revised player reached 20 safe clicks {gap:.2f} seconds earlier."),
        (400, 32, f'At 20 s, {earlier["safe_at_20"]} squares are clear on the left and '
                  f'{revised["safe_at_20"]} on the right.'),
        (revised["finish"], 25, "The revised player has cleared the board."),
        (earlier["finish"], 65, f"Both players won. The revised player finished {lead:.2f} seconds earlier."),
    ]
    previous = start + 12
    caption = "One safe click can uncover several squares."
    for stop, hold, headline in stops:
        assert previous < stop
        for tick in range(previous + 4, stop, 4):
            yield tick, 1, caption, "race"
        yield stop, hold, headline, None
        previous = stop
        caption = "Both players follow the same click sequence." if stop == 400 else headline


def layout(fonts, cameras, demo):
    def font(name, size):
        return ImageFont.truetype(str(fonts / (name + ".ttf")), size)

    title = font("dm-sans-bold", 44)
    clock = font("barlow-semibold", 43)
    label = font("dm-sans-bold", 28)
    note = font("dm-sans", 23)
    status = font("barlow-semibold", 27)
    value = font("barlow-semibold", 35)
    canvas = Image.new("RGB", SIZE, "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((38, 55), "Minesweeper", font=title, fill=INK, anchor="ls")
    draw.line((40, 109, 998, 109), fill=RULE, width=2)
    for role, x in LEFT.items():
        draw.text((x, 146), TITLES[role], font=label, fill=BLUE if role == "trial" else INK, anchor="ls")
        draw.text((x, 762), "20th safe click", font=note, fill=SUB, anchor="ls")
        draw.text((x + 248, 762), "Finish time", font=note, fill=SUB, anchor="ls")
        draw.line((x + 222, 745, x + 222, 807), fill=RULE, width=2)

    def panel(tick, caption, stage):
        frame = canvas.copy()
        draw = ImageDraw.Draw(frame)
        draw.text((40, 89), caption, font=note, fill=SUB, anchor="ls")
        draw.text((998, 55), f"{tick / FPS:.2f} s", font=clock, fill=INK, anchor="rs")
        speed = "Game time · 4× speed" if stage == "race" else "Game time"
        assert note.getlength(caption) + note.getlength(speed) < 938
        draw.text((998, 89), speed, font=note, fill=SUB, anchor="rs")
        for role, x in LEFT.items():
            camera = cameras[role]
            revised = role == "trial"
            ink = BLUE if revised else INK
            board = picture(camera["folder"], camera["frames"][tick])
            frame.paste(board, (x, CAMERA_Y))
            count = sum(a["frame"] <= tick for a in camera["actions"])
            text = f"{count} safe clicks" if count != 1 else "1 safe click"
            target = None
            if stage == "clue":
                target = demo["clue"]
            if stage in ("early", "late"):
                if stage == "early" and not revised:
                    text = "Waiting"
                    target = demo["clue"]
                else:
                    text = "0.4 s between clicks" if revised else "0.6 s between clicks"
                    target = demo["target"]
            if target:
                cx, cy = x + target["x"], CAMERA_Y + target["y"] - TOP
                draw.rectangle((cx - 20, cy - 20, cx + 20, cy + 20), outline=BLUE, width=3)
            draw.text((x + 459, 146), text, font=status, fill=ink, anchor="rs")
            for dx, mark in ((0, "twentieth"), (248, "finish")):
                when = camera[mark]
                time = f"{when / FPS:.2f} s" if tick >= when else "—"
                draw.text((x + dx, 805), time, font=value, fill=ink if tick >= when else SUB, anchor="ls")
        return frame

    return panel


def render(lab, fonts, output):
    cameras, demo = load(lab)
    panel = layout(fonts, cameras, demo)
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", "-metadata", "comment=" + LICENSE, str(output)]
    total = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for tick, repeats, caption, stage in timeline(cameras, demo):
            pixels = panel(tick, caption, stage).tobytes()
            for _ in range(repeats):
                encoder.stdin.write(pixels)
            total += repeats
    if encoder.returncode:
        raise SystemExit(encoder.returncode)
    return dict(frames=total, seconds=total / FPS, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest(), example=demo["start"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for field in ("lab", "fonts", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.fonts, args.output)))
