"""Render the opening decision and the four TILTED practices from checked cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from os import link
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw


GAME, FPS, SIZE = "tilted", 20, 1200
ROLES = ("parent", "candidate")
BEFORE, AFTER = "#ffbe71", "#55dfbd"
INK, PAPER, DIM, LINE = "#0c1826", "#f5f7fa", "#bbcddd", "#2b4158"
BOARD = (120, 0, 520, 400)
FIELD = (65, 6, 255, 200)
DETAIL = (70, 50, 178, 158)
PARENT = "5f1c12431ecd544fe12ce31d12a5beebc9ecdc523bbaded60cc7fe49d7dbc8e3"


def camera(style, folder, card):
    track = style["camera"](folder, card)
    requests = (folder / "camera-requests.jsonl").read_bytes().splitlines()
    taps = []
    for step in map(json.loads, requests[1:]):
        tick, fields = step["frame"], step["fields"]
        reply = track["replies"][tick - 4]
        receipt = fields["last_action"]
        assert receipt["ok"] and receipt["frame"] == tick and receipt["tool"] == reply[0]
        if reply == style["TAP"]:
            hold, = [p for p in fields["program"] if p["keys"]]
            assert hold["start_frame"] == tick and hold["end_frame"] == tick + 2
            taps.append(tick)
        else:
            assert reply == style["SKIP"]
    assert track["down"] == {t for start in taps for t in (start, start + 1)}
    track["taps"] = taps
    track["score"] = card["scores"]["60"]
    return track


def footage(benchmarks, study, root, style):
    reader = run_path(str(benchmarks / "round-entry/one-key/evidence.py"))["Recordings"](benchmarks)
    panel = style["read"](study / "summary.json")
    freeze = style["pinned"](study / "freeze.json", panel["freeze"])
    players = panel["players"]
    assert players == freeze["players"] and players["parent"] == PARENT
    assert panel["selected"] == players["candidate" if panel["panel_passed"] else "parent"]
    assert panel["totals"]["steps"] == panel["totals"]["replayed"] == 7792
    assert freeze["game"] == GAME and freeze["seconds"] == [60, 60, 60, 600]
    cameras, scores = {}, []
    for index, pair in enumerate(panel["pairs"]):
        base = study / str(index) / "episodes" / GAME
        seconds = pair["seconds"]
        assert seconds == freeze["seconds"][index]
        row = dict(seed=pair["seed"], seconds=seconds)
        for role in ROLES:
            arm = pair["live"][role]
            report = style["pinned"](base / (role + ".json"), arm["report"])
            assert report["game"] == GAME and report["role"] == role and report["seed"] == pair["seed"]
            card, replay = report["recorded"], report["replay"]
            assert card["notebook"] == replay["notebook"] == report["notebook"] == players[role]
            assert card["steps"] == replay["matching"] == seconds * 5 - 1
            assert card["ordered_requests"] == replay["ordered_requests"]
            assert report["archive"] == arm["archive"]
            assert set(arm["points"]) == {"60", str(seconds)}
            for cutoff, points in arm["points"].items():
                score = card["scores"][cutoff]
                witness = arm["witnesses"][cutoff]
                assert points == score["points"] and witness["frame"] == score["frame"]
                assert len(witness["jpegs"]) == 2 and 2 <= score["frame"] <= FPS * int(cutoff) - 4
            row[role] = dict(points=arm["points"], report=arm["report"], witnesses=arm["witnesses"])
            if index == 0:
                path = base / (role + ".tar.xz")
                assert style["digest"](path) == arm["archive"]["sha256"]
                assert reader.restore(path, [role], root / GAME) == arm["archive"]["pictures"]
                track = camera(style, root / GAME / role, card)
                tick = track["score"]["frame"]
                assert track["views"][tick - 2:tick] == arm["witnesses"]["60"]["jpegs"]
                assert sha256("".join(track["views"]).encode()).hexdigest() == arm["minute_pictures"]
                cameras[role] = track
        scores.append(row)
    assert len({row["seed"] for row in scores}) == 4
    left, right = cameras.values()
    first = next(i for i in left["replies"] if left["replies"][i] != right["replies"][i])
    image = next(i for i, (a, b) in enumerate(zip(left["views"], right["views"], strict=True), 1) if a != b)
    comparison = panel["pairs"][0]["comparison"]
    assert first == comparison["first_difference"] and image == comparison["first_different_picture"]
    assert first + 4 < image
    return cameras, dict(summary=style["digest"](study / "summary.json"), players=players, scores=scores,
                         selected=panel["selected"], first_request=first, first_picture=image,
                         presses={r: t["taps"] for r, t in cameras.items()})


def observe(path):
    """Measure runner pixels and project the tops of the visible supports."""
    with Image.open(path) as image:
        image.draft("RGB", (320, 200))
        assert image.size == (320, 200)
        field = image.crop(FIELD)
    gray = np.asarray(field.convert("L"))
    margin = round(.09 * field.height)
    dark = gray < 128
    dark[:margin] = False
    y, x = np.nonzero(dark)
    if not 20 <= len(x) <= 80 or not (7 <= np.ptp(x) <= 13 and 7 <= np.ptp(y) <= 13):
        return None
    if (np.ptp(np.asarray(field), axis=2) > 64).mean() >= .01:
        return None
    ink = (gray >= 128) & (gray < 190)
    ink[:, ink.sum(axis=0) > .55 * field.height] = False
    ledges = []
    bands = np.flatnonzero(np.diff(np.pad(ink.sum(axis=1) >= 4, 1)))
    for top, bottom in bands.reshape(-1, 2):
        if not 3 <= bottom - top <= .16 * field.height:
            continue
        strip = ink[top:bottom]
        edges = np.flatnonzero(np.diff(np.pad(strip.any(axis=0), 1)))
        for left, right in edges.reshape(-1, 2):
            if right - left >= .11 * field.width:
                y0 = top + np.median(strip[:, left:right].argmax(axis=0))
                ledges.append((int(left), int(right), float(y0)))
    if not 1 <= len(ledges) <= 10:
        return None
    return dict(x=float(x.min() + x.max() + 1) / 2, y=float(y.min() + y.max() + 1) / 2,
                foot=int(y.max()) + 1, ledges=ledges, dark=dark)


def measure(root, role, track, end):
    folder = root / GAME / role / "pictures"
    positions = {}
    for tick, key in enumerate(track["views"][:end], 1):
        path = folder / (key + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == key
        positions[tick] = observe(path)
    track["positions"] = positions


def evidence(mark):
    return {key: value for key, value in mark.items() if key != "dark"}


def vision(view, tick):
    """Use the same crop for the recorded image and the measured features."""
    sample = view.cameras[GAME]["candidate"]["positions"][tick]
    photo = view.frame(GAME, "candidate", tick)
    previous = view.cameras[GAME]["candidate"]["positions"][tick - 4]
    dx = sample["x"] - previous["x"]
    direction = "left" if dx < 0 else "right"
    tile = photo.crop(tuple((v + FIELD[i % 2]) * 2 for i, v in enumerate(DETAIL)))
    mask = Image.new("RGB", (190, 194), "#132c42")
    mask.paste(AFTER, mask=Image.fromarray(sample["dark"]))
    draw = ImageDraw.Draw(mask)
    for left, right, y in sample["ledges"]:
        draw.rectangle((left, y, right - 1, y + 2), fill="#83bcff")
    for x, title, source in ((48, "Camera close-up", tile), (616, "Tracked pixels", mask.crop(DETAIL))):
        view.text(x, 246, title, 43, PAPER, True)
        view.canvas.paste(source.resize((536, 536), Image.Resampling.NEAREST), (x, 315))
    view.text(48, 919, f"{abs(dx):g} px {direction} in 200 ms", 41, PAPER, True, 398)
    start, tip = (550, 468) if dx < 0 else (468, 550)
    base = tip + (18 if dx < 0 else -18)
    view.draw.line((start, 939, tip, 939), AFTER, 7)
    view.draw.line((base, 921, tip, 939, base, 957), AFTER, 7, joint="curve")
    for x, color, label in ((616, AFTER, "Runner"), (850, "#83bcff", "Ledge tops")):
        view.draw.rectangle((x, 923, x + 32, 955), color)
        view.text(x + 51, 920, label, 38, PAPER, True)


def replay(view, tick, result):
    for i, (role, label, color, trail) in enumerate((
            ("parent", "SDCP 48", BEFORE, "#a14505"),
            ("candidate", "SDCP 50", AFTER, "#00705c"))):
        player = view.cameras[GAME][role]
        x = 48 + i * 568
        t = player["score"]["frame"] if result else tick
        count = sum(f <= t for f in player["taps"])
        note = f"At {t / FPS:.2f} s" if result else ("1 tap" if count == 1 else f"{count} taps")
        view.text(x, 246, label, 43, color, True)
        view.text(x + 536, 252, note, 36, PAPER, True, 274, "rt")
        board = view.frame(GAME, role, t).crop(BOARD)
        view.canvas.paste(board.resize((536, 536), Image.Resampling.NEAREST), (x, 315))
        view.draw.rectangle((x, 851, x + 535, 857), color)
        if result:
            view.text(x + 268, 906, f"{player['score']['points']:,} points", 71, color, True, 536, "mt")
            continue
        # The same annotations on both cameras help the viewer follow the runner.
        if 53 <= t <= 88:
            center, = [bar for bar in player["positions"][t]["ledges"] if bar[0] == 90 and bar[2] > 100]
            left, right, top = center
            edge = 315 + round((top + 6) * 2.68)
            view.draw.line((x + round((left + 5) * 2.68), edge, x + round((right + 5) * 2.68), edge),
                           fill="#2164b4", width=6)
        for frame in range(t - 19, t - 4, 3):
            mark = player["positions"][frame]
            if mark:
                cx = x + round((mark["x"] + 5) * 2.68)
                cy = 315 + round((mark["y"] + 6) * 2.68)
                view.draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=trail)
        down = t in player["down"]
        queued = player["replies"][t - t % 4][0] == "press_key"
        view.draw.rounded_rectangle((x, 900, x + 253, 980), 13, color if down else LINE)
        view.text(x + 126, 924, "Space down" if down else "Space up", 34,
                  INK if down else PAPER, True, 232, "mt")
        action = "Tap queued" if queued else "Skip"
        view.text(x + 536, 922, "100 ms tap" if down else action, 37, color, True, 265, "rt")


def results(view, scores):
    view.text(48, 237, "Best score so far. The fourth run lasted ten minutes.", 39, DIM, True, 1104)
    for x, label, color in ((48, "Run", DIM), (284, "Time", DIM),
                            (743, "SDCP 48", BEFORE), (1152, "SDCP 50", AFTER)):
        view.text(x, 341, label, 40, color, True, anchor="lt" if x < 500 else "rt")
    for i in range(5):
        y = 410 + 116 * i
        row = scores[min(i, 3)]
        cutoff = "600" if i == 4 else "60"
        if i == 4:
            view.draw.rectangle((32, y - 9, 1168, y + 99), "#193447")
        name = ("First", "Second", "Third", "Fourth", "Fourth")[i]
        view.text(48, y + 20, name, 44, PAPER, True)
        view.text(284, y + 24, "10 min" if i == 4 else "1 min", 38, DIM)
        left, right = (row[r]["points"][cutoff] for r in ROLES)
        view.text(743, y + 13, f"{left:,}", 59, BEFORE if left >= right else DIM, True, 270, "rt")
        view.text(1152, y + 13, f"{right:,}", 59, AFTER if right >= left else DIM, True, 270, "rt")


def paint(view, scene, tick, scores):
    view.canvas = Image.new("RGB", (SIZE, SIZE), INK)
    view.draw = ImageDraw.Draw(view.canvas)
    mode = scene["mode"]
    view.text(48, 44, "SDCP    /    TILTED", 32, AFTER, True)
    label = "LOCAL PRACTICE"
    if mode in ("play", "vision"):
        view.text(600, 44, f"{tick / FPS:.2f} s", 34, PAPER, True, anchor="mt")
        if scene["first"] == scene["last"]:
            label = "PAUSED"
        else:
            label = "REAL TIME" if scene["copies"] == 1 else f"{scene['copies']}× SLOWER"
    view.text(1152, 44, label, 32, DIM, True, anchor="rt")
    view.text(48, 118, scene["title"], 69, PAPER, True, 1104)
    if mode == "vision":
        vision(view, tick)
    elif mode == "table":
        results(view, scores)
    else:
        replay(view, tick, mode == "score")
    view.draw.line((48, 1030, 1152, 1030), LINE, 3)
    view.text(600, 1084, scene["caption"], 46, PAPER, True, 1104, "mt")
    return view.canvas


def verify_motion(root, cameras, sources):
    left, right = cameras.values()
    for role, track in cameras.items():
        measure(root, role, track, 128)
    old, new = left["positions"], right["positions"]
    assert sources["first_request"] == 64 and sources["first_picture"] == 69
    assert left["taps"][:5] == [8, 28, 48, 68, 88]
    assert right["taps"][:3] == [8, 28, 48] and 88 <= right["taps"][3] <= 100
    assert left["replies"][64][0] == "press_key" and right["replies"][64][0] == "skip"
    assert new[48]["x"] - new[44]["x"] == new[48]["x"] - new[52]["x"] == 4
    for t, y in ((48, 100), (52, 104), (64, 117), (88, 125)):
        assert (90, 127, y) in new[t]["ledges"]
    assert new[48]["foot"] - new[52]["foot"] == 2
    assert new[64]["x"] > new[68]["x"] > new[72]["x"]
    assert old[68]["x"] < old[72]["x"] and old[88]["x"] > 127
    assert 90 < new[88]["x"] < 127 and abs(new[88]["foot"] - 125) <= 3
    sources["movement"] = {}
    for role, track in cameras.items():
        sources["movement"][role] = {
            tick: evidence(track["positions"][tick]) for tick in (44, 48, 52, 64, 68, 72, 88)}


def storyboard(sources):
    scenes = []

    def clip(start, end, copies, title, caption, mode="play"):
        scenes.append(dict(first=start, last=end, copies=copies, title=title, caption=caption, mode=mode))

    def pause(tick, seconds, *args):
        clip(tick, tick, round(seconds * FPS), *args)

    pause(24, 3.5, "Can one tap cost a landing?", "Both players use Space to jump and turn.")
    clip(25, 48, 5, "SDCP 48 looks for color", "The runner is gray. I added dots to trace its path.")
    pause(48, 4.5, "What SDCP 50 sees", "It picks out the darkest pixels below the score.", "vision")
    pause(52, 4.5, "One tap reversed the runner", "It also rose 6 pixels relative to the ledge.", "vision")
    clip(53, 64, 6, "Both are heading left", "The blue line marks the ledge they can reach.")
    pause(64, 3.5, "Only SDCP 48 asks for a tap", "SDCP 50 skips to keep moving toward the ledge.")
    clip(65, 68, 7, "The tap arrives 200 ms later", "SDCP 48 is about to reverse again.")
    pause(68, 1.8, "The tap arrives 200 ms later", "SDCP 48 is about to reverse again.")
    clip(69, 88, 6, "The runners split", "Watch the ledge in the middle.")
    pause(88, 3.5, "Only SDCP 50 lands on the ledge", "The extra tap sent SDCP 48 too far right.")
    clip(89, 128, 2, "Watch the next jump", "SDCP 50 takes off from the higher platform.")
    pause(128, 5.0, "Best score in the first minute", "Each camera stops when its best score is confirmed.", "score")
    chosen = "50" if sources["selected"] == sources["players"]["candidate"] else "48"
    pause(128, 9.0, "Three more starts in the same game",
          f"I kept SDCP {chosen} after the ten-minute test.", "table")
    return scenes


def render(benchmarks, study, output, root):
    style = run_path(str(benchmarks / "round-entry/still-questions/film.py"))
    cameras, sources = footage(benchmarks, study, root, style)
    verify_motion(root, cameras, sources)
    view = style["Renderer"](benchmarks.parent / "site/fonts", root, {GAME: cameras}, sources)
    scenes = storyboard(sources)
    encoded = root / "film.mp4"
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE}x{SIZE}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(encoded)]
    frames = 0
    with Popen(command, stdin=PIPE) as encoder:
        with encoder.stdin:
            for scene in scenes:
                scene["starts_at_s"] = frames / FPS
                for tick in range(scene["first"], scene["last"] + 1):
                    pixels = paint(view, scene, tick, sources["scores"]).tobytes()
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    assert 50 * FPS <= frames <= 65 * FPS
    link(encoded, output)
    return dict(video=style["digest"](output), game=GAME, sources=sources, fps=FPS, frames=frames,
                seconds=frames / FPS, scenes=scenes, board_crop=BOARD, half_size_field=FIELD,
                detail_crop=DETAIL, original_jpegs={r: sorted(keys) for r, keys in view.used[GAME].items()})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "study", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError(args.output)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        print(json.dumps(render(args.benchmarks, args.study, args.output, Path(temp)), indent=2, allow_nan=False))
