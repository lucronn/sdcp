"""Render the two paired browser recordings from their practice cameras.

python -I -B film.py LAB SITE_FONTS OUTPUT.mp4

LAB contains freeze.json, comparison.json and the extracted pairs. Each
crosshair shows the requested point until the game displays its result.
"""

from argparse import ArgumentParser, RawDescriptionHelpFormatter
from hashlib import sha256
from io import BytesIO
import json
from math import dist
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


PARENT = "228c9813d4d5242acec47e93385d03fdb653a2dc8b5785eeb11c1eabda2a8dbd"
FPS = 20
SIZE = (1400, 904)
INK, MUTED, BLUE, PENALTY = "#162d47", "#415a70", "#184cc5", "#a93526"
SIDES = {"parent": (40, "Previous player", INK), "trial": (720, "Revised player", BLUE)}


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Hash mismatch for {path}")
    return data


def camera(folder, card, case, notebook, photograph):
    evidence = card["evidence"]
    packets = json.loads(checked(folder / "pictures.json", evidence["pictures.json"]))
    turns = list(map(json.loads, checked(folder / "turns.jsonl", evidence["turns.jsonl"]).splitlines()))
    assert notebook == card["notebook"] and card["seed"] == case["seed"]
    assert len(packets) == len(turns) == card["steps"] == 149 and card["receipts"] == 148
    assert all(packets[0]["info"][key] == case[key] for key in ("description", "controls"))
    pictures, frames, scenes = {}, {}, {}
    for turn, packet in zip(turns, packets, strict=True):
        tick = len(frames) + 4
        assert packet["frame"] == turn["frame"] == tick
        assert packet["seconds"] == turn["seconds"] == tick / FPS and len(packet["recent"]) == 4
        for seconds, key in packet["recent"]:
            frame = len(frames) + 1
            assert seconds == frame / FPS and len(key) == 64 and key.isalnum()
            if key not in pictures:
                jpeg = checked(folder / "pictures" / (key + ".jpg"), key)
                pictures[key] = jpeg, photograph(jpeg)
            frames[frame], scenes[frame] = pictures[key]
            if frame > 1:
                assert scenes[frame]["marks"].startswith(scenes[frame - 1]["marks"])
        assert packet["recent"][-1][1] == turn["image_sha256"] == packet["image"]
    assert len(frames) == card["pictures"] == 596
    assert packets[0]["recent"][0][1] == card["first"]
    marks = scenes[len(frames)]["marks"]
    assert marks == card["lamps"] and marks.count("H") == card["verified"]
    assert marks.count("C") + marks.count("G") == card["forbidden"]

    opening = card["opening"]
    if opening:
        first = opening["first_play_frame"]
        assert sha256(frames[first]).hexdigest() == opening["first_play_picture"]
        assert scenes[first - 1]["title"] and not scenes[first]["title"]
    else:
        assert all(scene["title"] for scene in scenes.values())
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
        lit = shot["first_lit"]
        assert lit in (shot["applied"], shot["applied"] + 1)
        assert sha256(frames[lit - 1]).hexdigest() == shot["before"]
        assert sha256(frames[lit]).hexdigest() == shot["picture"]
        assert shot["lane"] == len(scenes[lit]["marks"])
        assert scenes[lit - 1]["marks"] + shot["result"] == scenes[lit]["marks"]
        assert shot["verified"] == (shot["result"] == "H")
        request = scenes[shot["request"]]
        assert shot["blocker"] == request["blocker"]
        for scene, key in ((request, "center"), (scenes[lit - 1], "last_center")):
            target = scene["objects"][shot["target"]]
            assert [target["x"], target["y"]] == shot[key]
    return frames, scenes, events


def typefaces(folder):
    faces = {"meta": ("barlow-semibold", 29), "title": ("dm-sans-bold", 57),
             "name": ("dm-sans-bold", 38), "copy": ("dm-sans", 35),
             "label": ("dm-sans-bold", 24), "detail": ("dm-sans", 30),
             "score": ("dm-sans-bold", 45)}
    return {key: ImageFont.truetype(str(folder / (name + ".ttf")), size)
            for key, (name, size) in faces.items()}


def marker(draw, event):
    x, y = event["point"]
    if "first_play_frame" in event:
        draw.ellipse((x - 58, y - 58, x + 58, y + 58), outline="#fff090", width=4)
        return
    for color, weight in (("#101a28", 5), ("#fff090", 3)):
        draw.ellipse((x - 18, y - 18, x + 18, y + 18), outline=color, width=weight)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            draw.line((x + dx * 11, y + dy * 11, x + dx * 26, y + dy * 26), color, width=weight)
    draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill="white")


def label(draw, font, obj, text, color):
    x, y = obj["x"], obj["y"]
    side = 1 if x <= 320 else -1
    assert font.getlength(text) < 245
    draw.line((x + side * 55, y, x + side * 68, y), color, width=2)
    draw.text((x + side * 75, y), text, font=font, anchor="lm" if side > 0 else "rm", fill=color)


def view(camera_data, tick, font, annotate):
    frames, scenes, events = camera_data
    with Image.open(BytesIO(frames[tick])) as source:
        face = source.convert("RGB")
    draw = ImageDraw.Draw(face)
    scene = scenes[tick]
    if annotate and scene["objects"] and scene["blocker"]:
        blocker = scene["blocker"]
        tint = {"green": "#72ee91", "cyan": "#66ecf2"}[blocker]
        label(draw, font, scene["objects"]["big"], blocker.capitalize() + " center", tint)
        label(draw, font, scene["objects"]["small"], "Clear red", "white")
    for event in events:
        stop = event.get("first_lit", event.get("first_play_frame"))
        if event["request"] <= tick < stop:
            marker(draw, event)
    return face, scene["marks"]


def timeline(name, pair):
    trial = pair["trial"]
    first = trial["shots"][0]
    holds = {trial["opening"]["request"]: 45, first["request"]: 51 if name == "icon" else 23,
             first["first_lit"]: 36 if name == "icon" else 14, trial["pictures"]: 54}
    # Keep each shot intact on both sides. Shorten the gaps between attempts.
    action = {frame for card in pair.values() for shot in card["shots"]
              for frame in range(shot["request"], shot["first_lit"] + 1)}
    for tick in range(1, trial["pictures"] + 1):
        if tick == trial["pictures"]:
            yield tick, "Final frame", holds[tick]
        elif tick in holds:
            yield tick, "Paused", holds[tick]
        elif name == "icon" and first["request"] < tick < first["first_lit"]:
            yield tick, "¼× speed", 4
        elif tick in action or tick <= 44:
            yield tick, "Real time", 1
        elif tick % 4 == 0:
            yield tick, "4× speed", 1


def detail(marks, card, tick):
    if not card["opening"]:
        return "Waiting at Start", MUTED
    if tick < card["opening"]["first_play_frame"]:
        return ("Starting" if tick >= card["opening"]["request"] else "Start screen"), MUTED
    penalties = marks.count("G") + marks.count("C")
    message = "1 penalty" if penalties == 1 else f"{penalties} penalties"
    return message, PENALTY if penalties else MUTED


def caption(name, tick, pair):
    old, new = pair["parent"], pair["trial"]
    shot = new["shots"][0]
    if tick == new["pictures"]:
        if not old["opening"]:
            return f'The previous player skipped all {old["steps"]} turns. The revision hit {new["verified"]} of 14.'
        count = old["lamps"].count("C")
        frequency = "once" if count == 1 else f"{count} times"
        return f"The previous player hit cyan {frequency}. The revision avoided both colors."
    if name == "word":
        if not old["opening"]:
            if tick <= shot["request"]:
                return "The old player rejects three colors in the goal. The revised player starts."
            return "The old player stays on the menu. Each white light on the right confirms a hit."
        return "The crosshairs show each click. White lights confirm hits."
    if tick < shot["request"]:
        return "The old player drops the cyan rule when it reads the start command."
    if tick < shot["first_lit"]:
        if shot["verified"] and shot["blocker"] and shot["target"] == "small":
            lead = dist(shot["center"], shot["point"])
            if dist(shot["last_center"], shot["point"]) < lead:
                return f'The revised player aims {lead:.0f} pixels ahead of the smaller red target.'
        return "The crosshairs mark the points each player chose."
    if tick <= 44 and old["shots"]:
        left = old["shots"][0]
        if left["first_lit"] <= tick and left["result"] == "C" and shot["verified"]:
            return "The left player hits cyan and takes a penalty. The right player hits red."
    return "The crosshairs mark each click. White lights confirm hits."


def chapter(lab, plan, report, name, fonts, photograph):
    case, pair = plan["cases"][name], report["games"][name]
    cameras = {}
    for role in SIDES:
        folder = lab / "pairs" / f"{name}-{role}" / "game"
        cameras[role] = camera(folder, pair[role], case, plan["notebooks"][role], photograph)
    prefix = report["matching_pictures"][name]
    assert prefix >= 4 and all(cameras["parent"][0][t] == cameras["trial"][0][t] for t in range(1, prefix + 1))
    assert pair["trial"]["forbidden"] == 0
    first = pair["trial"]["shots"][0]
    if name == "icon":
        assert "Ignore cyan targets." in case["controls"] and "Avoid green targets." in case["description"]
        title = "Hit red. Avoid green and cyan."
        instruction = "The goal mentions green. The controls add “Ignore cyan targets.”"
    else:
        assert case["description"] == "Hit red targets. Avoid green and cyan targets."
        title = "Now both colors share one sentence"
        instruction = f'“{case["description"]}”'

    for tick, pace, repeat in timeline(name, pair):
        page = Image.new("RGB", SIZE, "#f7f9fc")
        draw = ImageDraw.Draw(page)

        def text(x, y, message, style, color, width, anchor="ls"):
            font = fonts[style]
            assert font.getlength(message) <= width, f"Text overflow: {message}"
            draw.text((x, y), message, font=font, fill=color, anchor=anchor)

        text(40, 49, "SDCP   /   KAGGLE PRACTICE", "meta", BLUE, 735)
        text(1360, 49, f"GAME TIME   {tick / FPS:.2f} s    /    {pace.upper()}", "meta", MUTED, 570, "rs")
        text(38, 126, title, "title", INK, 1322)
        text(40, 182, instruction, "copy", MUTED, 1320)
        draw.rectangle((40, 210, 1360, 214), fill="#cdd8e3")
        draw.rectangle((40, 210, 40 + round(1320 * tick / pair["trial"]["pictures"]), 214), fill=BLUE)
        for role, (x, player, color) in SIDES.items():
            face, marks = view(cameras[role], tick, fonts["label"], tick == first["request"])
            text(x, 270, player, "name", color, 640)
            page.paste(face, (x, 293))
            text(x, 760, f'{marks.count("H")} / 14 hits', "score", color, 284)
            extra, tint = detail(marks, pair[role], tick)
            text(x + 640, 760, extra, "detail", tint, 346, "rs")
        draw.line((40, 798, 1360, 798), fill="#cdd8e3", width=2)
        text(40, 862, caption(name, tick, pair), "copy", INK, 1320)
        yield page.tobytes(), repeat


def render(lab, fonts, output):
    report = json.loads((lab / "comparison.json").read_bytes())
    plan = json.loads(checked(lab / "freeze.json", report["freeze_sha256"]))
    assert plan["notebooks"]["parent"] == PARENT and report["passed"]
    assert set(plan["cases"]) == set(report["games"]) == {"icon", "word"}
    assert report["totals"] == dict(steps=596, pictures=2384, receipts=592, input_timeouts=0)
    judge = Path(__file__).with_name("compare.py")
    checked(judge, plan["judge"])
    photograph = run_path(str(judge))["photograph"]
    styles = typefaces(fonts)
    total, starts = 0, {}
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "hazards.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for name in ("icon", "word"):
                starts[name] = total / FPS
                for frame, repeat in chapter(lab, plan, report, name, styles, photograph):
                    for _ in range(repeat):
                        encoder.stdin.write(frame)
                    total += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(movie)
    return dict(frames=total, seconds=total / FPS, starts=starts, bytes=output.stat().st_size,
                sha256=sha256(output.read_bytes()).hexdigest(), freeze_sha256=report["freeze_sha256"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    for arg in ("lab", "fonts", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and choose a new file")
    print(json.dumps(render(args.lab, args.fonts, args.output), indent=2))
