"""Render an aligned, half-speed comparison using only the recorded LIFTUP cameras."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SIZE = 1440, 810
FPS = 20
PAPER = "#f5f7fa"
MUTED = "#b5c6d7"
BG = "#101c2a"
BEFORE = "#ffbe71"
AFTER = "#55dfbd"
LINE = "#304156"
ROLES = ("parent", "candidate")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def footage(benchmarks, root):
    sys.path.insert(0, str(benchmarks / "round-entry/one-key"))
    from evidence import Recordings
    source = HERE / "episodes/games/liftup"
    result = read(HERE / "outcome.json")
    plan = read(HERE / "registration.json")
    summary = read(HERE / "episodes/summary.json")
    assert result["registration"] == digest(HERE / "registration.json") == summary["registration"]
    record = summary["games"]["liftup"]
    assert digest(source / "capture.json") == record["capture"]
    capture = read(source / "capture.json")
    assert capture["archive"] == record["archive"]
    archive = source / "pictures.tar.xz"
    assert digest(archive) == capture["archive"]["sha256"]
    count = Recordings(benchmarks).restore(archive, capture["order"], root)
    assert count == capture["archive"]["pictures"]
    controls = plan["games"]["liftup"]["registry"]["controls"]
    assert capture["controls"] == controls
    heading = controls.splitlines()[0].removeprefix("Space is the only button. ")
    films = {}
    for role in ROLES:
        folder = root / role
        card = capture["players"][role]
        assert all(digest(folder / key) == value for key, value in card["evidence"].items())
        turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
        assert len(turns) == 299 and turns[0]["frame"] == 4
        if role == "candidate":
            assert turns[0]["tool"] == "press_key" and turns[0]["params"] == {"key": "Space", "hold_ms": 100}
            assert turns[1]["previous"]["tool"] == "press_key" and turns[1]["previous"]["ok"]
            assert turns[1]["previous"]["frame"] == 8
            assert all(t["tool"] == "skip" for t in turns[1:])
        else:
            assert all(t["tool"] == "skip" for t in turns)
        pictures = read(folder / "pictures.json")
        if role == "candidate":
            assert pictures[1]["held"]["keys"] == ["Space"] and pictures[2]["held"]["keys"] == []
        frames = {round(t * 20): key for turn in pictures for t, key in turn["recent"]}
        assert sorted(frames) == list(range(1, 1197))
        films[role] = frames
    assert films["parent"][4] == films["candidate"][4]
    changed = next(t for t in films["parent"] if films["parent"][t] != films["candidate"][t])
    assert changed > 4
    return heading, films, changed, result


def render(benchmarks, output, root):
    heading, films, changed, result = footage(benchmarks, root)
    journal = read(HERE / "episodes/summary.json")["games"]["liftup"]
    scores = [journal["live"][role]["scores"]["60"]["points"] for role in ROLES]
    starts = [result["opening"][role]["correct_single_openings"] for role in ROLES]
    assert starts == [2, 10] and all(result["opening"][r]["forbidden_openings"] == 0 for r in ROLES)
    fonts = benchmarks.parent / "site/fonts"
    sources = {r: set() for r in ROLES}

    @lru_cache(maxsize=32)
    def face(size, bold):
        path = fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")
        return ImageFont.truetype(str(path), size)

    @lru_cache(maxsize=16)
    def jpeg(role, key):
        data = (root / role / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        picture = Image.open(BytesIO(data)).convert("RGB")
        assert picture.size == (640, 400)
        return picture

    scenes = []

    def pause(tick, seconds, title, detail, mode="PAUSED"):
        scenes.append(dict(first=tick, last=tick, copies=round(seconds*FPS), title=title, detail=detail, mode=mode))

    def play(first, last, title, detail):
        scenes.append(dict(first=first, last=last, copies=2, title=title, detail=detail, mode="HALF SPEED"))

    pause(4, 4, "Same game. Same first picture.", "Both players were also told to hold Space to move up fast.")
    pause(4, 4, "Only one player asks to start.", "Revision 37 skipped. Revision 38 understood the opening even without a restart instruction.", "FIRST REPLY")
    play(5, 8, scenes[-1]["title"], scenes[-1]["detail"])
    pause(8, 3, "Space is down on the right.", "The game confirmed the press. SDCP requested a 100 ms tap.", "RECEIPT")
    play(9, 60, "The game starts on the right.", "Revision 38 sends no more key presses. The game runs at 20 frames per second.")
    play(61, 120, "The game says to hold Space to move up fast.", "This player knows how to start. It still needs to decide when to hold.")
    pause(240, 4, "At 12 seconds, the new player has lost.", "It pressed Space once. It never held the key to move up.", "GAME OVER")
    pause(1196, 4, "Best score on screen in one minute", "Practice scores come from the game. Kaggle scores the agent in a separate run.", "SCORES")
    pause(4, 5, "How often did the player start correctly?", "The target was 12. Both players waited on all 16 instructions where a tap would be wrong.", "WORDING TEST")

    def draw_frame(tick, scene):
        canvas = Image.new("RGB", SIZE, BG)
        draw = ImageDraw.Draw(canvas)

        def text(x, y, words, size, color=PAPER, bold=False, width=1320, right=False):
            font = face(size, bold)
            assert font.getlength(words) <= width, words
            draw.text((x, y), words, font=font, anchor="rt" if right else "lt", fill=color)

        mode = scene["mode"]
        label = "SDCP    /    FIRST MOVES" if mode == "WORDING TEST" else "SDCP    /    LIFTUP"
        text(60, 34, label, 23, AFTER, True, 390)
        text(1380, 34, mode, 22, MUTED, True, 300, True)
        if mode != "WORDING TEST":
            text(720, 34, f"Game time   {tick/20:.2f} s", 22, MUTED, width=360, right=True)
        headline = "16 new ways to say “start the game”" if mode == "WORDING TEST" else "“" + heading + "”"
        text(60, 82, headline, 45, PAPER, True)
        for idx, role in enumerate(ROLES):
            x = (60, 740)[idx]
            color = (BEFORE, AFTER)[idx]
            text(x, 159, f"Revision {37 + idx}", 28, color, True, 240)
            if mode == "WORDING TEST":
                status = ""
            elif mode == "SCORES":
                status = f"{scores[idx]:,} " + ("point" if scores[idx] == 1 else "points")
            elif mode == "PAUSED":
                status = "Reading controls"
            elif not idx:
                status = "Skip" if tick < 8 else "No key pressed"
            elif tick < 8:
                status = "Space   /   100 ms"
            elif tick < 10:
                status = "Space down"
            else:
                status = "One tap"
            text(x+640, 160, status, 26, color, True, 386, True)
            if mode != "WORDING TEST":
                key = films[role][tick]
                sources[role].add(key)
                canvas.paste(jpeg(role, key), (x, 207))
            draw.rectangle((x, 608, x+639, 612), fill=color)
            if mode == "WORDING TEST":
                draw.rectangle((x, 207, x+639, 606), fill="#192c40")
                text(x+42, 260, f"{starts[idx]} / 16", 82, color, True, 555)
                text(x+43, 379, "correct openings", 33, PAPER, width=560)
                for i in range(16):
                    left = x + 42 + 35*i
                    draw.rounded_rectangle((left, 465, left+28, 532), radius=4,
                                           fill=color if i < starts[idx] else LINE)
        text(60, 659, scene["title"], 43, PAPER, True)
        text(60, 732, scene["detail"], 27, MUTED)
        return canvas

    output.parent.mkdir(exist_ok=True, parents=True)
    assert not output.exists()
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "2",
               "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    frame_count = 0
    with Popen(command, stdin=PIPE) as encoder:
        with encoder.stdin:
            for scene in scenes:
                for tick in range(scene["first"], scene["last"] + 1):
                    pixels = draw_frame(tick, scene).tobytes()
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frame_count += 1
        assert encoder.wait() == 0
    return dict(video=digest(output), fps=FPS, frames=frame_count, first_different_camera_frame=changed,
                original_jpegs={r: sorted(keys) for r, keys in sources.items()}, scenes=scenes)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep assertions enabled")
    with TemporaryDirectory() as folder:
        print(json.dumps(render(args.benchmarks.resolve(), args.output, Path(folder)), indent=2))
