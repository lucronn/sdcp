"""Make the first gameplay decision visible on synchronized, half-speed practice cameras."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
audit = run_path(str(HERE / "play.py"))
digest, read, pinned = (audit[name] for name in ("digest", "read", "pinned"))
style = run_path(str(HERE.parent / "single-opening/film.py"))
FPS, SIZE, ROLES = style["FPS"], style["SIZE"], style["ROLES"]
PAPER, MUTED, BG, BEFORE, AFTER, LINE = (style[k] for k in ("PAPER", "MUTED", "BG", "BEFORE", "AFTER", "LINE"))


def scores(game):
    return [game["live"][role]["scores"]["60"]["points"] for role in ROLES]


def checked_games():
    summary = read(HERE / "episodes/summary.json")
    plan = pinned(HERE / "registration.json", summary["registration"])
    freeze = pinned(HERE / "freeze.json", plan["freeze"])
    for field in ("names", "known", "fresh", "freeze", "public_comment"):
        assert summary[field] == plan[field], field
    assert plan["known"] == ["bwalls", "liftup"] and len(plan["fresh"]) == 2
    assert plan["names"] == plan["known"] + plan["fresh"]
    assert set(summary["games"]) == set(plan["names"])
    fresh = dict(win=0, tie=0, loss=0)
    for name, game in summary["games"].items():
        case = plan["games"][name]
        directory = HERE / "episodes/games" / name
        capture = pinned(directory / "capture.json", game["capture"])
        assert capture["registration"] == summary["registration"]
        assert capture["game"] == name and capture["seed"] == case["seed"]
        assert capture["controls"] == case["registry"]["controls"]
        assert capture["archive"] == game["archive"]
        assert digest(directory / "pictures.tar.xz") == game["archive"]["sha256"]
        for role, card in capture["players"].items():
            assert card["notebook"] == freeze["players"][role]["notebook"] == summary["players"][role]
            assert card["scores"] == game["live"][role]["scores"]
            assert card["relay_ms"]["maximum"] < 200
        left, right = scores(game)
        assert right - left == game["candidate_minus_parent"]["60"]
        if name in plan["fresh"]:
            fresh["win" if right > left else "loss" if right < left else "tie"] += 1
    assert summary["fresh_candidate_vs_parent"]["60"] == fresh
    return plan, summary


def camera(folder, card, live):
    """Read each press from the request log and key state from the delivered program."""
    audit["panel"]["verify_files"](folder, card["evidence"])
    turns = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    requests = map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines())
    pictures = read(folder / "pictures.json")
    views, down, replies = [], set(), {}
    for turn, packet, picture in zip(turns, requests, pictures, strict=True):
        tick = turn["frame"]
        assert tick == packet["frame"] == picture["frame"] == len(views) + 4
        for seconds, key in picture["recent"]:
            assert round(seconds * FPS) == len(views) + 1
            views.append(key)
        for part in packet["fields"]["program"]:
            if part["keys"]:
                assert part["keys"] == ["Space"]
                down.update(range(part["start_frame"], part["end_frame"]))
        assert picture["held"]["keys"] == (["Space"] if tick in down else [])
        replies[tick] = [turn["tool"], turn["params"]]
    assert len(views) == 1196 and len(replies) == 299
    evidence = audit["actions"](folder, views, list(replies.values()))
    assert all(live[k] == v for k, v in evidence.items())
    changed = set(audit["motion"](folder, views, 1, len(views)))
    return dict(views=views, down=down, replies=replies, changed=changed)


def restore(reader, name, root, game):
    source = HERE / "episodes/games" / name
    card = read(source / "capture.json")
    count = reader.restore(source / "pictures.tar.xz", card["order"], root)
    assert count == card["archive"]["pictures"]
    cameras = {role: camera(root / role, card["players"][role], game["live"][role]) for role in ROLES}
    left, right = (cameras[role]["views"] for role in ROLES)
    first = next((i for i, pair in enumerate(zip(left, right, strict=True), 1) if pair[0] != pair[1]), None)
    assert first == game["comparison"]["first_different_picture"]
    return cameras


def storyboard(games):
    scenes = []

    def pause(name, frame, length, headline, caption):
        scenes.append(dict(game=name, first=frame, last=frame, copies=round(length * FPS),
                           headline=headline, caption=caption))

    def play(name, start, headline, caption):
        scenes.append(dict(game=name, first=start, last=start + 79, copies=2, headline=headline, caption=caption))

    game = games["liftup"]
    old, new = (game["live"][r] for r in ROLES)
    assert game["comparison"]["matched_opening"] and old["first_play"] is None and new["confirmed_play"]
    move = new["first_play"]
    duration = move["params"]["hold_ms"]
    delivery = move["receipt"]["frame"]
    assert delivery == move["frame"] + 4 and duration >= 400
    assert game["comparison"]["matched_pictures"] >= delivery
    pause("liftup", 4, 4, "Tap Space to start. Hold it to move up.",
          "Both players request the same 100 ms tap. Watch what happens after they let go.")
    pause("liftup", 8, 3, "Both taps reached the game.",
          "Space is down. Both players let the tap finish.")
    pause("liftup", move["frame"], 5, "Space is up and the picture has changed.",
          f"Revision 38 waits. Revision 39 sees motion and asks to hold Space for {duration} ms.")
    pause("liftup", delivery, 3, "Only the player on the right is holding Space.",
          "The game confirmed the hold. Both cameras still show the same picture.")
    play("liftup", delivery + 1, "The game sends four pictures at a time.",
         "Each bright mark shows a frame that changed from the one before it.")
    pause("liftup", 181, 4, "The left player is out at 9.05 seconds.",
          "The right player is still moving. Watch the blue arrows and the platform.")
    pause("liftup", 289, 4.5, "The right player lasted 5.4 seconds longer.",
          "GAME OVER appeared at 14.45 seconds. Both scored zero.")
    pause("bwalls", 39, 5, "Two frames confirm a point at 1.95 seconds.",
          "Both players tapped Space to start. Only revision 39 tapped it again to shoot.")
    pause("bwalls", 56, 6, "Revision 39 tried to shoot GAME OVER.",
          "I replayed the same turn with the last picture held still. It skipped the shot.")

    assert all(row["calls"] == {"press_key": 1, "skip": 298} for row in games["count"]["live"].values())
    pause("count", 12, 5, "How many shapes match the symbol at the top?",
          "Tap Space to stop the counter when it reaches the right answer.")
    pause("count", 92, 5, "One match. Time to tap.",
          "Revision 39 needed a second change by 1.0 s. It came at 4.45 s.")
    pause("count", 152, 4.5, "Both players let the answer go by.",
          "The counter reached two. The game shows the correct answer in the middle.")
    assert all(row["calls"] == {"skip": 299} for row in games["dmissile"]["live"].values())
    pause("dmissile", 200, 4, "Ten seconds in. Still on the title screen.",
          "The instructions said to tap Space to start. The next line said to tap it to launch.")
    pause("dmissile", 1196, 6, "One minute. Zero presses.",
          "I changed “Launch” to “Fire” in a replay of the opening. Revision 39 tapped immediately.")
    pause(None, 0, 7.5, "Best on-screen score in one minute", "Each pair used the same controls and starting conditions.")
    return scenes


class Renderer:
    def __init__(self, fonts, root, cameras, summary):
        self.fonts = fonts
        self.root = root
        self.cameras = cameras
        self.summary = summary
        self.used = {game: {r: set() for r in ROLES} for game in cameras}

    @lru_cache(maxsize=48)
    def face(self, size, bold):
        return ImageFont.truetype(str(self.fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)

    def text(self, x, y, words, size, color=PAPER, bold=False, width=1320, anchor="lt"):
        font = self.face(size, bold)
        while font.getlength(words) > width and size > 21:
            size -= 1
            font = self.face(size, bold)
        assert font.getlength(words) <= width, words
        self.draw.text((x, y), words, fill=color, font=font, anchor=anchor)

    @lru_cache(maxsize=16)
    def picture(self, name, role, key):
        data = (self.root / name / role / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        frame = Image.open(BytesIO(data)).convert("RGB")
        assert frame.size == (640, 400)
        return frame

    def panel(self, name, role, index, tick):
        track = self.cameras[name][role]
        x, color = ((60, BEFORE), (740, AFTER))[index]
        key = track["views"][tick - 1]
        self.used[name][role].add(key)
        self.canvas.paste(self.picture(name, role, key), (x, 183))
        self.draw.rectangle((x, 583, x + 639, 587), fill=color)
        self.text(x, 136, f"Revision {38 + index}", 28, color, True)
        last = tick - tick % 4
        tool, params = track["replies"][last]
        reply = "Skip" if tool == "skip" else f"Request {params.get('hold_ms', 100)} ms"
        self.text(x + 320, 139, reply, 24, width=225, anchor="mt")
        held = tick in track["down"]
        self.draw.rounded_rectangle((x + 469, 128, x + 639, 165), radius=8, fill=color if held else LINE)
        self.text(x + 554, 138, "Space down" if held else "Space up", 22, BG if held else PAPER, True, 155, "mt")
        count = 0
        for i in range(4):
            changed = last - 3 + i in track["changed"]
            count += changed
            left = x + i * 33
            self.draw.rounded_rectangle((left, 610, left + 26, 623), radius=3, fill=color if changed else LINE)
        self.text(x + 145, 606, f"{count} of 4 frames changed", 22, MUTED)
        presses = sum(t <= tick and move[0] == "press_key" for t, move in track["replies"].items())
        label = "1 press" if presses == 1 else f"{presses} presses"
        self.text(x + 640, 606, label, 22, color, True, 200, "rt")

    def table(self, scene):
        self.text(60, 35, "SDCP    /    PRACTICE RESULTS", 23, AFTER, True)
        self.text(60, 91, scene["headline"], 55, PAPER, True)
        self.text(60, 173, scene["caption"], 28, MUTED)
        for x, label, color in ((60, "Test", MUTED), (410, "Game", MUTED),
                                (1040, "Revision 38", BEFORE), (1332, "Revision 39", AFTER)):
            self.text(x, 262, label, 27, color, True, anchor="rt" if x > 900 else "lt")
        for i, name in enumerate(self.summary["names"]):
            y = 319 + i * 83
            self.draw.rectangle((60, y, 1380, y + 76), fill="#192c40" if i < 2 else "#193447")
            self.text(84, y + 25, "Rematch" if i < 2 else "New game", 28, MUTED)
            self.text(410, y + 20, name.upper(), 35, PAPER, True, 390)
            left, right = scores(self.summary["games"][name])
            self.text(1040, y + 20, f"{left:,}", 38, BEFORE, True, 210, "rt")
            self.text(1332, y + 20, f"{right:,}", 38, AFTER, True, 210, "rt")
        fresh = self.summary["fresh_candidate_vs_parent"]["60"]
        totals = [f"{fresh[k]} {k if fresh[k] == 1 else plural}"
                  for k, plural in (("win", "wins"), ("tie", "ties"), ("loss", "losses"))]
        self.text(60, 699, "Revision 39 on the two new games", 34, PAPER, True)
        self.text(1380, 699, "   ·   ".join(totals), 34, AFTER, True, 610, "rt")

    def render(self, scene, tick):
        self.canvas = Image.new("RGB", SIZE, BG)
        self.draw = ImageDraw.Draw(self.canvas)
        name = scene["game"]
        if name is None:
            self.table(scene)
        else:
            self.text(60, 29, "SDCP    /    " + name.upper(), 23, AFTER, True, 420)
            self.text(720, 29, f"Game time   {tick / FPS:.2f} s", 22, MUTED, anchor="mt")
            speed = "HALF SPEED" if scene["copies"] == 2 else "PAUSED"
            self.text(1380, 29, speed, 22, MUTED, True, anchor="rt")
            title = {"liftup": "What happens after the first tap?",
                     "bwalls": "The same button fires a shot."}.get(name, "Can it play a new game?")
            self.text(60, 68, title, 44, PAPER, True)
            for i, role in enumerate(ROLES):
                self.panel(name, role, i, tick)
            self.text(60, 659, scene["headline"], 42, PAPER, True)
            self.text(60, 731, scene["caption"], 28, MUTED)
        return self.canvas.tobytes()


def render(benchmarks, output, root):
    sys.path.insert(0, str(benchmarks / "round-entry/one-key"))
    from evidence import Recordings

    plan, summary = checked_games()
    games = summary["games"]
    assert plan["fresh"] == ["count", "dmissile"]
    replay = read(HERE / "replay-candidate.json")
    assert replay["summary"] == digest(HERE / "episodes/summary.json") and replay["matching"] == 1196
    shot = replay["games"]["bwalls"]["diagnostic"]
    start = replay["games"]["dmissile"]["diagnostic"]
    tap = ["press_key", {"key": "Space", "hold_ms": 100}]
    assert shot["frame"] == 56 and shot["recorded"] == tap and shot["modified"] == ["skip", {}]
    assert start["frame"] == 4 and start["recorded"] == ["skip", {}] and start["modified"] == tap
    scenes = storyboard(games)
    reader = Recordings(benchmarks)
    cameras = {n: restore(reader, n, root / n, games[n]) for n in plan["names"]}
    for track in cameras["count"].values():
        assert sorted(track["changed"])[:2] == [10, 89]
        assert len(set(track["views"][9:88])) == 1
    # These are the boundaries of the game-over messages read from the original cameras.
    for name, role, first in (("liftup", "parent", 181), ("liftup", "candidate", 289),
                              ("bwalls", "candidate", 53)):
        views = cameras[name][role]["views"]
        assert views[first - 2] != views[first - 1] and len(set(views[first - 1:first + 300])) == 1
    record = games["bwalls"]["live"]["candidate"]["scores"]["60"]["records"]
    assert any(row["frame"] == 39 and row["points"] == 1 for row in record)
    assert cameras["bwalls"]["candidate"]["replies"][56][0] == "press_key"
    assert cameras["bwalls"]["candidate"]["changed"].intersection(range(53, 57)) == {53}
    renderer = Renderer(benchmarks.parent / "site/fonts", root, cameras, summary)
    output.parent.mkdir(exist_ok=True, parents=True)
    assert not output.exists()
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "2",
               "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    frames = 0
    with Popen(command, stdin=PIPE) as encoder:
        with encoder.stdin:
            for scene in scenes:
                for tick in range(scene["first"], scene["last"] + 1):
                    pixels = renderer.render(scene, tick)
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    return dict(video=digest(output), summary=digest(HERE / "episodes/summary.json"),
                fps=FPS, frames=frames, scenes=scenes, shown=list(cameras),
                original_jpegs={name: {r: sorted(keys) for r, keys in sides.items()}
                                for name, sides in renderer.used.items()})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep assertions enabled")
    with TemporaryDirectory() as folder:
        print(json.dumps(render(args.benchmarks.resolve(), args.output, Path(folder)), indent=2))
