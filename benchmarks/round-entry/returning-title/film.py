"""Render the title comparison and synchronized game footage from the archived JPEGs."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
STYLE = run_path(str(HERE.parent / "still-questions/film.py"))
PAPER, MUTED, BG, BEFORE, AFTER, LINE = (STYLE[k] for k in ("PAPER", "MUTED", "BG", "BEFORE", "AFTER", "LINE"))
FPS, SIZE, ROLES = STYLE["FPS"], STYLE["SIZE"], STYLE["ROLES"]
read, digest = STYLE["read"], STYLE["digest"]
GAME = "dmissile"


def footage(reader, root, game):
    tracks = {}
    sources = (
        ("parent", "previous", "original_archive", HERE.parent / "sampled-history/ten-minutes.tar.xz"),
        ("candidate", "live", "archive", HERE / "episodes/dmissile.tar.xz"),
    )
    for role, side, key, archive in sources:
        meta = game[key]
        assert digest(archive) == meta["sha256"]
        base = root / role
        assert reader.restore(archive, ["candidate"], base) == meta["pictures"]
        folder = root / GAME / role
        folder.parent.mkdir(exist_ok=True)
        (base / "candidate").rename(folder)
        card = game[side]["recorded"]
        STYLE["verify_files"](folder, card["evidence"])
        views, down, presses, replies = [], set(), [], {}
        turns = map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
        requests = map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines())
        for row, obs, picture in zip(turns, requests, read(folder / "pictures.json"), strict=True):
            tick = row["frame"]
            assert tick == obs["frame"] == picture["frame"] == len(views) + 4
            for seconds, photo in picture["recent"]:
                assert round(seconds * FPS) == len(views) + 1
                views.append(photo)
            for part in obs["fields"]["program"]:
                if part["keys"]:
                    assert part["keys"] == ["Space"]
                    down.update(range(part["start_frame"], part["end_frame"]))
            assert picture["held"]["keys"] == (["Space"] if tick in down else [])
            if row["previous"].get("tool") == "press_key":
                assert row["previous"]["ok"] and tick in down
                presses.append(tick)
            replies[tick] = [row["tool"], row["params"]]
        assert len(views) == card["pictures"] == 11996 and len(replies) == card["steps"] == 2999
        tracks[role] = dict(views=views, down=down, presses=presses, replies=replies)
    a, b = (tracks[role] for role in ROLES)
    diff = next(t for t in a["replies"] if a["replies"][t] != b["replies"][t])
    assert diff == game["comparison"]["first_exact_difference"] == 1340
    assert a["views"][:diff + 4] == b["views"][:diff + 4]
    assert b["replies"][diff] == STYLE["TAP"] and a["replies"][diff] == STYLE["SKIP"]
    assert set(a["views"][1336:]) == {a["views"][1336]} and 1344 in b["presses"]
    return {GAME: tracks}


class Renderer(STYLE["Renderer"]):
    def cameras_at(self, tick, zoom):
        for role, x, color, label in (("parent", 60, BEFORE, "Earlier player"), ("candidate", 740, AFTER, "Revision 44")):
            track = self.cameras[GAME][role]
            self.text(x, 153, label, 30, color, True)
            choice = tick - tick % 4
            tool, params = track["replies"][choice]
            action = "Skip" if tool == "skip" else f"Press {params['hold_ms']} ms"
            self.text(x + 328, 158, action, 25, PAPER, True, 219, "mt")
            held = tick in track["down"]
            self.draw.rounded_rectangle((x + 469, 144, x + 639, 188), 9, color if held else LINE)
            self.text(x + 554, 155, "Space down" if held else "Space up", 23, BG if held else PAPER, True, 158, "mt")
            image = self.frame(GAME, role, tick)
            if zoom:
                image = image.crop((128, 4, 512, 244)).resize((640, 400), Image.Resampling.NEAREST)
            self.canvas.paste(image, (x, 204))
            if zoom and tick == 1404 and role == "candidate":
                self.draw.rounded_rectangle((x + 234, 205, x + 282, 243), 7, outline="#00664e", width=4)
            self.draw.rectangle((x, 604, x + 639, 608), color)
            self.text(x, 625, f"Last decision   {choice / FPS:.2f} s", 23, MUTED)
            count = bisect_right(track["presses"], tick)
            self.text(x + 640, 625, f"{count} presses delivered", 23, color, True, anchor="rt")

    def match(self, tick):
        for x, frame, title, color in ((60, 4, "Opening   /   0.20 s", PAPER),
                                        (740, tick, f"Current view   /   {tick / FPS:.2f} s", AFTER)):
            image = self.frame(GAME, "candidate", frame)
            self.text(x, 155, title, 30, color, True)
            self.canvas.paste(image, (x, 204))
            self.draw.line((x, 284, x + 639, 284), "#6b7683", width=2)
            for start, end in ((96, 139), (201, 272)):
                self.draw.rounded_rectangle((x + 150, 204 + start, x + 490, 204 + end),
                                           7, outline="#00755e" if frame == 4 or tick == 1340 or start == 96
                                           else "#ad5010", width=4)
        opening = self.frame(GAME, "candidate", 4).crop((0, 80, 640, 400))
        current = self.frame(GAME, "candidate", tick).crop((0, 80, 640, 400))
        matched = current == opening
        assert matched == (tick == 1340)
        self.text(60, 626, "Ignore the score above the line", 23, MUTED)
        self.text(740, 626, "Both blocks match" if matched else "Controls missing", 23,
                  AFTER if matched else BEFORE, True)

    def timeline(self):
        for role, label, side, color, y in (("parent", "Earlier player", "previous", BEFORE, 182),
                                            ("candidate", "Revision 44", "live", AFTER, 400)):
            presses = self.cameras[GAME][role]["presses"]
            starts = self.summary["games"][GAME][side]["titles"]["delivered_starts"]
            word = "start" if starts == 1 else "starts"
            self.text(60, y, label, 33, color, True)
            self.text(1380, y, f"{starts} {word}     /     {len(presses)} presses", 30, PAPER, True, anchor="rt")
            self.draw.rectangle((60, y + 61, 1380, y + 148), "#203245")
            for tick in presses:
                x = 60 + round(1320 * tick / (600 * FPS))
                self.draw.line((x, y + 67, x, y + 142), color, width=2)
            for minutes in range(0, 11, 2):
                self.text(60 + 132 * minutes, y + 161, f"{minutes}m", 23, MUTED,
                          anchor="lt" if not minutes else "rt" if minutes == 10 else "mt")

    def results(self):
        for x, label in ((60, "Game"), (686, "Time"), (1008, "Earlier best"), (1350, "New best")):
            self.text(x, 181, label, 29, MUTED, True, anchor="lt" if x == 60 else "rt")
        for i, name in enumerate((GAME, "bwalls", "liftup")):
            row = self.summary["games"][name]
            y = 240 + 128 * i
            self.draw.rectangle((60, y, 1380, y + 112), "#1b3043")
            self.text(88, y + 34, name.upper(), 43, PAPER, True)
            self.text(686, y + 38, f"{row['seconds'] // 60} min", 36, PAPER, anchor="rt")
            for x, side, color in ((1008, "previous", BEFORE), (1350, "live", AFTER)):
                best = row[side]["recorded"]["scores"][str(row["seconds"])]["points"]
                self.text(x, y + 27, str(best), 54, color, True, anchor="rt")
        self.text(60, 636, "Best score visible in two consecutive pictures", 24, MUTED)

    def render(self, scene, tick):
        self.canvas = Image.new("RGB", SIZE, BG)
        self.draw = ImageDraw.Draw(self.canvas)
        mode = scene["mode"]
        self.text(60, 27, "SDCP    /    LOCAL PRACTICE", 24, AFTER, True)
        if mode in ("pair", "zoom"):
            self.text(720, 27, f"DMISSILE     /     {tick / FPS:.2f} s", 24, MUTED, anchor="mt")
            speed = "PAUSED" if scene["first"] == scene["last"] else f"{scene['copies']}× SLOWER"
            self.text(1380, 27, ("CLOSE-UP     /     " if mode == "zoom" else "") + speed,
                      23, MUTED, True, anchor="rt")
            self.cameras_at(tick, mode == "zoom")
        elif mode == "match":
            self.text(1380, 27, "OPENING CHECK    /    PAUSED", 23, MUTED, True, anchor="rt")
            self.match(tick)
        elif mode == "timeline":
            self.timeline()
        else:
            assert mode == "results"
            self.results()
        self.text(60, 70, scene["headline"], 48, PAPER, True)
        self.draw.line((60, 680, 1380, 680), fill=LINE, width=2)
        self.text(60, 718, scene["caption"], 31, PAPER)
        return self.canvas.tobytes()


def storyboard(tracks, game):
    earlier, player = tracks["parent"], tracks["candidate"]
    change = game["live"]["titles"]["events"][1]
    assert change["confirmed_play"] and change["packet"] == 1340 and change["delivery"] == 1344
    assert earlier["presses"][-1] == 1012 and player["presses"][:118] == earlier["presses"]
    assert change["first_play"] == 1404 and change["first_play_delivery"] == 1408
    assert [t for t in player["presses"] if 1344 < t <= 1432] == [1408, 1420, 1432]
    old = game["previous"]["recorded"]["scores"]["600"]
    best = game["live"]["recorded"]["scores"]["600"]
    assert old["points"] == 19
    cuts = []

    def clip(view, first, last, copies, headline, caption):
        cuts.append(dict(mode=view, first=first, last=last, copies=copies, headline=headline, caption=caption))

    def freeze(view, frame, seconds, headline, caption):
        clip(view, frame, frame, seconds * FPS, headline, caption)

    freeze("pair", 1016, 6, "Fifty seconds in. Both players have 19.",
           "I gave each player ten minutes. The one on the left has already made its last move.")
    freeze("match", 1308, 6, "Is this the start screen again?",
           "The title is back. The controls are missing. SDCP waits.")
    freeze("match", 1340, 6, "Now the controls match too.",
           "All four recent pictures match the opening below the score. The rules allow another round.")
    freeze("pair", 1340, 5, "Same screen. First different decision.",
           "The earlier player skips. Revision 44 asks for a 100 ms tap on Space.")
    clip("pair", 1341, 1352, 8, "The game applies the tap 0.2 seconds later.",
         "Watch the key indicator, then the score in the top left. It resets to zero.")
    clip("pair", 1353, 1404, 2, "Wait for a target.",
         "The left screen stays like this for the last 8 minutes and 53 seconds.")
    freeze("zoom", 1404, 5, "A red mark appears at the top.",
           "The player reacts to motion. It still has to work out where to aim.")
    clip("pair", 1405, 1436, 4, "Try a different rhythm.",
         "The first round used a tap every 0.4 seconds. These taps are 0.6 seconds apart.")
    assert game["live"]["titles"]["events"][5]["packet"] == 6900
    for tick in (7876, 7916):
        assert player["replies"][tick] == ["press_key", {"key": "Space", "hold_ms": 1800}]
        assert all(frame in player["down"] for frame in range(tick + 4, tick + 40))
    assert any(row["points"] == 37 and row["frame"] <= 7948 for row in best["records"])
    freeze("pair", 7876, 6, "Round six. One point so far.",
           "Now it holds Space for 1.8 seconds at a time. A long press turns the missile.")
    clip("pair", 7877, 7916, 4, "Watch the blue missile turn.",
         "Skip lets the current press run. The key stays down until the hold ends.")
    clip("pair", 7917, 7948, 6, "The multiplier reaches nine.",
         "Watch the score in the upper left of the right panel.")
    freeze("zoom", 7948, 5, "From 1 to 37 in 3.6 seconds.",
           "The game ended almost immediately. Convenient timing.")
    assert player["replies"][9224] == ["press_key", {"key": "Space", "hold_ms": 500}]
    assert any(row["points"] == 48 and row["frame"] <= 9272 for row in best["records"])
    clip("pair", 9224, 9272, 4, "Round seven. Half-second holds.",
         "The next missile catches a group just above the launch pad.")
    freeze("zoom", 9272, 5, "That takes it from 33 to 48.",
           "The 37 on the right was the previous record. The current score is on the left.")
    freeze("timeline", 0, 7, "Every press the game received.",
           "Each mark is one Space press. The gaps include the wait for the title screen to return.")
    freeze("results", 0, 7, "Three games. One higher score.",
           "I used the same controls and seed in each pair. These are familiar practice games.")
    return cuts


def render(output, root):
    benchmarks = HERE.parents[1]
    sys.path.insert(0, str(benchmarks / "round-entry/one-key"))
    from evidence import Recordings

    summary = read(HERE / "live.json")
    game = summary["games"][GAME]
    cameras = footage(Recordings(benchmarks), root, game)
    scenes = storyboard(cameras[GAME], game)
    renderer = Renderer(benchmarks.parent / "site/fonts", root, cameras, summary)
    output.parent.mkdir(exist_ok=True, parents=True)
    if output.exists():
        raise FileExistsError(output)
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "2",
               "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    frames = 0
    with Popen(command, stdin=PIPE) as encoder:
        with encoder.stdin:
            for scene in scenes:
                scene["starts_at_s"] = frames / FPS
                for tick in range(scene["first"], scene["last"] + 1):
                    pixels = renderer.render(scene, tick)
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    return dict(video=digest(output), summary=digest(HERE / "live.json"), fps=FPS, frames=frames,
                scenes=scenes, original_jpegs={r: sorted(keys) for r, keys in renderer.used[GAME].items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as folder:
        print(json.dumps(render(args.output.resolve(), Path(folder)), indent=2))
