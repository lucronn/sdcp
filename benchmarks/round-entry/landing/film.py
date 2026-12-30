"""Render the ordinary ten-minute JUJUMP comparison from the verified recordings."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
import json
from os import link
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
GAME = "jujump"
ROLES = ("parent", "candidate")
FPS, SIDE = 20, 1200
BOARD = (120, 0, 520, 400)
INK, PAPER, DIM = "#0c1826", "#f5f7fa", "#bbcddd"
ORANGE, MINT, LINE = "#ffbe71", "#55dfbd", "#2b4158"
TEAL = "#00614f"
PRIOR = "1be6be3f005bf0485167271ed2fc002f47d0061f400fdc51665fd46de7766210"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def track(folder, deliveries, locate):
    pictures = json.loads((folder / "pictures.json").read_bytes())
    turns = map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
    frames, replies, down = [], {}, set()
    for row, picture in zip(turns, pictures, strict=True):
        tick = row["frame"]
        assert tick == picture["frame"] == len(frames) + 4
        for time, key in picture["recent"]:
            assert round(time * FPS) == len(frames) + 1
            frames.append(key)
        assert frames[-1] == picture["image"] == row["image_sha256"]
        if picture["held"]["keys"]:
            assert picture["held"]["keys"] == ["Space"]
            down.update((tick, tick + 1))
        replies[tick] = [row["tool"], row["params"]]
    result = dict(views=frames, down=down, replies=replies)
    controls = pictures[0]["info"]["controls"]
    assert controls.endswith("Press Space to jump.")
    taps = deliveries(folder, result, controls)
    positions = {}
    for tick in range(50, 502):
        key = frames[tick - 1]
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        positions[tick] = locate(data)
    # Count new edge contacts confirmed by two pictures of horizontal arrest.
    landings = []
    for tick in range(51, 501):
        previous, now, following = (positions[f] for f in (tick - 1, tick, tick + 1))
        if (not previous.touching and now.touching and following.touching
                and abs(now.x - following.x) <= .75 and abs(previous.x - now.x) >= 1):
            landings.append(tick)
    return dict(result, taps=taps, controls=controls, positions=positions, landings=landings)


def footage(style, reader, deliveries, locate, benchmarks, episodes, root):
    source = benchmarks / "round-entry/named-controls/episodes/jujump"
    old = style["pinned"](source / "candidate.json", PRIOR)
    reports = episodes / "0"
    summary = episodes / "summary.json"
    if summary.exists():
        pair, = [p for p in style["read"](summary)["pairs"] if p["delay_ms"] == 0]
    cameras, sources = {}, {}
    for role in ROLES:
        report = reports / (role + ".json")
        meta = style["read"](report)
        card, replay = meta["recorded"], meta["replay"]
        assert meta["game"] == GAME and meta["role"] == role and meta["delay_ms"] == 0
        assert meta["seed"] == old["seed"] and meta["seconds"] == 600
        assert meta["notebook"] == replay["notebook"] == card["notebook"]
        assert card["steps"] == replay["matching"] == 2999 and card["receipts"] == 2998
        assert card["ordered_requests"] == replay["ordered_requests"]
        if summary.exists():
            assert digest(report) == pair["live"][role]["report"]
        if role == "parent":
            assert meta["prior_report"] == PRIOR and meta["archive"] == old["archive"]
            assert replay == old["replay"]
        archive = (source if role == "parent" else reports) / "candidate.tar.xz"
        assert meta["archive_role"] == "candidate" and digest(archive) == meta["archive"]["sha256"]
        raw = root / role
        assert reader.restore(archive, ["candidate"], raw) == meta["archive"]["pictures"]
        folder = root / GAME / role
        folder.parent.mkdir(exist_ok=True)
        (raw / "candidate").rename(folder)
        style["verify_files"](folder, card["evidence"])
        play = track(folder, deliveries, locate)
        assert len(play["views"]) == 11996
        score = card["scores"]["600"]
        frame = score["frame"]
        assert play["views"][frame - 2:frame] == score["jpegs"]
        pending = play["replies"][11996][0] == "press_key"
        assert len(play["taps"]) + pending == card["calls"]["press_key"]
        play["score"] = dict(points=score["points"], frame=frame, jpegs=score["jpegs"])
        cameras[role] = play
        sources[role] = dict(notebook=card["notebook"], report=digest(report), archive=digest(archive),
                             ordered_requests=card["ordered_requests"], matching=replay["matching"],
                             receipts=card["receipts"], score=play["score"], landings=play["landings"],
                             taps=[t for t in play["taps"] if t["request"] <= 500])
    left, right = (cameras[role] for role in ROLES)
    assert left["controls"] == right["controls"] and left["score"]["points"] == 441
    assert left["views"][:61] == right["views"][:61] and left["views"][61] != right["views"][61]
    assert next(t for t in left["replies"] if left["replies"][t] != right["replies"][t]) == 56
    assert left["replies"][56] == ["skip", {}] and right["replies"][56][0] == "press_key"
    assert [p["taps"][3]["down"] for p in (left, right)] == [68, 60]
    assert right["positions"][62].x < right["positions"][61].x < left["positions"][62].x
    assert left["landings"][0] == 71 and right["landings"][0] == 65
    assert [t["request"] for t in left["taps"] if 324 <= t["request"] <= 480] == list(range(324, 481, 20))
    assert not any(324 <= f <= 480 for f in left["landings"])
    assert left["positions"][480].over and not any(right["positions"][f].over for f in range(50, 481))
    return cameras, dict(seed=old["seed"], controls=left["controls"], players=sources,
                         first_different_request=56, first_different_picture=62)


def storyboard(right):
    scenes = []

    def clip(start, end, copies, title, caption, mode="play"):
        scenes.append(dict(first=start, last=end, copies=copies, title=title, caption=caption, mode=mode))

    def pause(tick, seconds, *args):
        clip(tick, tick, round(seconds * FPS), *args)

    pause(56, 3.4, "When should you tap?", "Space makes the green block jump and turn.", "drift")
    clip(57, 60, 8, "SDCP 48 taps first", "The upper ledge ends just ahead.", "drift")
    pause(60, 1.6, "The key goes down", "The game applies the tap 0.2 seconds later.", "drift")
    clip(61, 65, 12, "Watch the right block turn", "It heads back toward the blue platform.", "drift")
    pause(65, 2.0, "The right block lands", "SDCP 47 has just requested its tap.", "land")
    clip(66, 71, 6, "The left block follows", "It catches the very edge.")
    pause(71, 1.6, "Two landings, 0.3 seconds apart", "Fast forward to 16.2 seconds.", "land")
    contacts = [f for f in right["landings"] if 331 <= f <= 464]
    assert contacts
    catch = contacts[-1]
    clip(324, 379, 2, "SDCP 47 taps once a second", "Count the landings from 16.2 seconds.", "count")
    assert catch >= 380
    clip(380, catch, 2, "SDCP 48 checks the next landing", "It compares tapping now with tapping later.", "count")
    pause(catch, 1.8, "The right block finds support", "Landing restores the height of the next jump.", "count")
    clip(catch + 1, 480, 2, "The left block falls through the gap", "One tap a second keeps it between ledges.", "count")
    pause(480, 2.2, "Game over on the left", "The right player is still on its first round.", "count")
    pause(480, 4.3, "Best score in ten minutes", "Each score stayed visible for two frames.", "result")
    return scenes


def mark(view, board_x, player, tick, mode, index):
    """Draw only on the editorial layer. The dots are earlier observed positions."""
    def point(t):
        p = player["positions"][t]
        return board_x + round((p.x - 60) * 2.68), 314 + round(p.y * 2.68)

    if mode == "drift":
        for f in range(max(50, tick - 10), tick - 3, 2):
            px, py = point(f)
            view.draw.ellipse((px - 4, py - 4, px + 4, py + 4), fill=TEAL)
    if ((mode == "land" and tick == player["landings"][0]) or
            (mode == "count" and index and tick in player["landings"])):
        px, py = point(tick)
        view.draw.ellipse((px - 34, py - 34, px + 34, py + 34), outline=TEAL, width=5)


def paint(view, scene, tick):
    view.canvas = Image.new("RGB", (SIDE, SIDE), INK)
    view.draw = ImageDraw.Draw(view.canvas)
    mode = scene["mode"]
    result = mode == "result"
    view.text(48, 44, "SDCP    /    JUJUMP", 32, MINT, True)
    speed = "PAUSED" if scene["first"] == scene["last"] else f"{scene['copies']}× SLOWER"
    view.text(1152, 44, "LOCAL PRACTICE" if result else speed, 32, DIM, True, anchor="rt")
    if not result:
        view.text(600, 44, f"{tick / FPS:.2f} s", 34, PAPER, True, anchor="mt")
    view.text(48, 120, scene["title"], 69, PAPER, True, 1104)
    for i, (role, color) in enumerate(zip(ROLES, (ORANGE, MINT), strict=True)):
        x = 48 + i * 568
        player = view.cameras[GAME][role]
        view.text(x, 247, f"SDCP {47 + i}", 43, color, True)
        frame = player["score"]["frame"] if result else tick
        if mode == "count":
            total = sum(324 <= f <= tick for f in player["landings"])
            label = "1 landing" if total == 1 else f"{total} landings"
        elif result:
            label = f"At {frame / FPS:.2f} s"
        else:
            count = bisect_right([t["down"] for t in player["taps"]], tick)
            label = f"{count} taps"
        view.text(x + 536, 254, label, 35, PAPER, True, 285, "rt")
        image = view.frame(GAME, role, frame).crop(BOARD).resize((536, 536), Image.Resampling.NEAREST)
        view.canvas.paste(image, (x, 314))
        view.draw.rectangle((x, 850, x + 535, 856), color)
        if result:
            view.text(x + 268, 901, f"{player['score']['points']:,} points", 74, color, True, 530, "mt")
            continue
        mark(view, x, player, tick, mode, i)
        down = tick in player["down"]
        view.draw.rounded_rectangle((x, 899, x + 252, 978), 14, color if down else LINE)
        view.text(x + 126, 922, "Space down" if down else "Space up", 35,
                  INK if down else PAPER, True, 236, "mt")
        queued = player["replies"][tick - tick % 4][0] == "press_key"
        state = "Tap queued" if queued else "Waiting"
        view.text(x + 535, 921, "100 ms" if down else state, 37, color, True, anchor="rt")
    view.draw.line((48, 1030, 1152, 1030), LINE, 3)
    view.text(600, 1086, scene["caption"], 46, PAPER, True, 1104, "mt")
    return view.canvas


def encode(view, scenes, output, root):
    encoded = root / "film.mp4"
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIDE}x{SIDE}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(encoded)]
    frames = 0
    with Popen(command, stdin=PIPE) as encoder:
        with encoder.stdin:
            for scene in scenes:
                scene["starts_at_s"] = frames / FPS
                for tick in range(scene["first"], scene["last"] + 1):
                    pixels = paint(view, scene, tick).tobytes()
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    link(encoded, output)
    return frames


def render(benchmarks, episodes, output, root):
    rounds = benchmarks / "round-entry"
    style = run_path(str(rounds / "still-questions/film.py"))
    reader = run_path(str(rounds / "one-key/evidence.py"))["Recordings"](benchmarks)
    deliveries = run_path(str(rounds / "named-controls/film.py"))["deliveries"]
    locate = run_path(str(HERE / "flight.py"))["locate"]
    cameras, sources = footage(style, reader, deliveries, locate, benchmarks, episodes, root)
    scenes = storyboard(cameras["candidate"])
    view = style["Renderer"](benchmarks.parent / "site/fonts", root, {GAME: cameras}, sources)
    frames = encode(view, scenes, output, root)
    return dict(video=digest(output), game=GAME, sources=sources, fps=FPS,
                frames=frames, seconds=frames / FPS, scenes=scenes, board_crop=BOARD,
                original_jpegs={GAME: {role: sorted(keys) for role, keys in view.used[GAME].items()}})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "episodes", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise FileExistsError(args.output)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        print(json.dumps(render(args.benchmarks, args.episodes, args.output, Path(temp)), indent=2, allow_nan=False))
