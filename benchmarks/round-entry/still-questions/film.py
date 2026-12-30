"""Render the synchronized COUNT and DMISSILE rematches, annotated crops and independent puzzle test."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
previous = run_path(str(HERE.parent / "first-round/film.py"))
digest, read, pinned, scores = (previous[k] for k in ("digest", "read", "pinned", "scores"))
FPS, SIZE, ROLES = (previous[k] for k in ("FPS", "SIZE", "ROLES"))
PAPER, MUTED, BG, BEFORE, AFTER, LINE = (previous[k] for k in ("PAPER", "MUTED", "BG", "BEFORE", "AFTER", "LINE"))
verify_files = previous["audit"]["panel"]["verify_files"]
TAP = ["press_key", {"key": "Space", "hold_ms": 100}]
SKIP = ["skip", {}]
# These pins identify the exact camera pictures used for the editorial zooms and captions.
ZERO = "d5980b1dc0def3a65012a2e168e4d304906d48977d3e3aca85cc91dad5db4bad"
ONE = "682d82aeb1af68de1b9afeeb4e1336de8d07f5476e928ce6a3371ea45c7ebd6e"
ERROR = "fee0e1ae17b445f5cf1412a4e35c0438b695fa2779fcbde9e1afcd2fb87b1110"


def camera(folder, card):
    verify_files(folder, card["evidence"])
    turns = map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
    requests = map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines())
    views, down, replies = [], set(), {}
    for turn, packet, picture in zip(turns, requests, read(folder / "pictures.json"), strict=True):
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
    return dict(views=views, down=down, replies=replies)


def footage(reader, root, summary, plan):
    cameras = {}
    for name in plan["names"]:
        game = summary["games"][name]
        case = plan["games"][name]
        path = HERE / "episodes/games" / name
        card = pinned(path / "capture.json", game["capture"])
        assert card["registration"] == summary["registration"] and card["game"] == name
        assert card["seed"] == case["seed"] and card["controls"] == case["registry"]["controls"]
        assert card["archive"] == game["archive"] and digest(path / "pictures.tar.xz") == card["archive"]["sha256"]
        n = reader.restore(path / "pictures.tar.xz", card["order"], root / name)
        assert n == card["archive"]["pictures"]
        pair = {}
        for role in ROLES:
            player = card["players"][role]
            assert player["notebook"] == summary["players"][role] and player["relay_ms"]["maximum"] < 200
            assert player["scores"] == game["live"][role]["scores"]
            pair[role] = camera(root / name / role, player)
        left, right = (pair[r]["views"] for r in ROLES)
        first = next((i for i, (a, b) in enumerate(zip(left, right, strict=True), 1) if a != b), None)
        assert first == game["comparison"]["first_different_picture"]
        assert first is None or first > game["comparison"]["matched_pictures"]
        first_move = next((f for f in pair["parent"]["replies"]
                           if pair["parent"]["replies"][f] != pair["candidate"]["replies"][f]), None)
        assert first_move == game["comparison"]["first_exact_difference"]
        cameras[name] = pair
    return cameras


def trials(summary, freeze):
    decks, gestures = [], []
    for role in ROLES:
        deck = read(HERE / f"puzzles-{role}.json")
        test = read(HERE / f"gestures-{role}.json")
        assert deck["notebook"] == test["player"] == freeze["players"][role]["notebook"] == summary["players"][role]
        assert deck["seed"] == summary["public_comment"] and len(deck["trials"]) == 32
        assert deck["generator"] == digest(HERE / "puzzles.py") == freeze["source"]["puzzles.py"]
        assert digest(HERE / "gestures.py") == freeze["source"]["gestures.py"]
        fingerprint = sha256()
        for pair in deck["trials"]:
            inputs = [pair["layout"], pair["valid"]["jpegs"], pair["control"]["jpegs"]]
            fingerprint.update(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode())
        assert fingerprint.hexdigest() == deck["deck"]
        for group, label, outcome in (("valid", "correct", "correct"), ("control", "withheld", "withheld")):
            assert deck["totals"][label] == sum(row[group]["outcome"] == outcome for row in deck["trials"])
        assert len(test["pairs"]) == 8 and test["launch_taps"] == sum(t["launch"] == TAP for t in test["pairs"])
        assert all(t["fire"] == TAP for t in test["pairs"])
        gestures.append(test["launch_taps"])
        decks.append(deck)
    assert decks[0]["deck"] == decks[1]["deck"]
    return decks, gestures


def storyboard(cameras, summary, gestures):
    scenes = []

    def pause(name, tick, seconds, headline, caption, view="pair"):
        scenes.append(dict(game=name, first=tick, last=tick, copies=round(seconds * FPS),
                           headline=headline, caption=caption, view=view))

    def play(name, start, end, headline, caption):
        scenes.append(dict(game=name, first=start, last=end, copies=4, headline=headline, caption=caption, view="pair"))

    count = cameras["count"]
    for track in count.values():
        assert track["views"][9:88] == [ZERO] * 79 and track["views"][88:96] == [ONE] * 8
        assert track["replies"][4] == TAP and 8 in track["down"]
    assert count["parent"]["views"][151] == ERROR and count["parent"]["replies"][92] == SKIP
    assert count["candidate"]["replies"][92] == TAP and 92 not in count["candidate"]["down"]
    assert 96 in count["candidate"]["down"] and 98 not in count["candidate"]["down"]
    games = summary["games"]
    result = games["count"]
    assert result["comparison"]["first_difference"] == 92
    assert result["live"]["candidate"]["first_play"]["receipt"]["frame"] == 96
    pause("count", 12, 5, "When should SDCP press Space?",
          "Both players tapped to start. Now they have to stop the counter at the right number.")
    pause("count", 12, 7, "How many shapes match the example?",
          "The game asks for diamonds. Only the shape at the bottom right matches.", "shapes")
    pause("count", 88, 5, "The board sat still for nearly four seconds.",
          "Revision 39 needed a second change by 1.00 s. Revision 40 remembered the answer and waited.")
    pause("count", 89, 5, "The counter finally moves.",
          "The counter reached one at 4.45 s. The players receive that picture at 4.60 s.", "counter")
    pause("count", 92, 5, "The counter reads one. Time to tap.",
          "Revision 40 requests a 100 ms press. Space is still up in both games.")
    pause("count", 96, 4.5, "The tap lands 200 ms later.",
          "Space is down on the right. The game took this picture just before applying the tap.")
    point = next((r for r in result["live"]["candidate"]["scores"]["60"]["records"] if r["points"] > 0), None)
    if point and 96 < point["frame"] <= 124:
        pause("count", point["frame"], 4.5, "Two frames confirm the first point.",
              "Check the score at the top left. The other player is still waiting.")
        play("count", point["frame"] + 1, point["frame"] + 24, "The new player keeps going.",
             "While revision 40 plays on, revision 39 lets the counter keep running.")
    else:
        play("count", 97, 120, "Watch the top left of each game.",
             "The two runs started with the same puzzle. Only the player on the right answered.")
        if point and 124 < point["frame"] <= 152:
            pause("count", point["frame"], 4.5, "Two frames confirm the first point.",
                  "Check the score at the top left of the right screen.")
    outcome = ("The counter reached two on the left. The large one is the correct answer."
               if point and point["frame"] <= 152 else "One was correct. Neither player has a confirmed point yet.")
    pause("count", 152, 4.5, "The game shows revision 39 the answer.", outcome)
    next_board = count["candidate"]
    assert next_board["views"][375] == "7c6445748dbd8bd5e1f5095d63c5a838b7763f98c72919e9b2c2b2c6ffe222b5"
    assert next_board["views"][431] == "ecbc13b54c9ae42b755b958ecb64c514d24356d4838ef25ddf66ae489bf68acf"
    assert all(next_board["replies"][tick] == SKIP for tick in range(376, 433, 4))
    pause("count", 376, 6, "Then the game asked for two shapes.",
          "Two triangles and one diamond. The counter on the right says three. Revision 40 waits.")
    pause("count", 432, 6, "Three was right. My test was wrong.",
          "I had taught the player to skip questions with two examples. The game wanted it to count both.")
    old, new = (cameras["dmissile"][r] for r in ROLES)
    assert old["replies"][4] == SKIP and new["replies"][4] == TAP and 8 in new["down"]
    assert games["dmissile"]["comparison"]["first_difference"] == 4
    assert old["views"][39] == old["views"][3] != new["views"][39]
    pause("dmissile", 4, 5.5, "One button has two jobs.",
          "The instructions say to tap Space to start. The title screen says to tap it to launch.")
    pause("dmissile", 12, 5, "The new player gets past the title screen.",
          "Revision 39 reads “Launch” as a second start command. Revision 40 treats it as a move.")
    pause("dmissile", 40, 5, "I tried eight ways to say how to start.",
          f"With “Launch” the players started {gestures[0]}/8 and {gestures[1]}/8 times. With “Fire” both started 8/8.")
    assert len(set(new["views"][11:20])) == 1
    assert all(reply == SKIP for tick, reply in new["replies"].items() if tick > 4)
    play("dmissile", 78, 107, "It started the game and never fired.",
         "The red blocks arrived too late. The player stopped checking for movement after one second.")
    pause(None, 0, 8, "Could it solve 32 new puzzles with one example?",
          "I also removed clues from 24 boards. Eight more had two examples. Both players skipped all eight.", "puzzles")
    pause(None, 0, 7.5, "How many points did each player earn?",
          "Each game ran for one minute per player. These are local practice scores.", "results")
    return scenes


class Renderer(previous["Renderer"]):
    def frame(self, name, role, tick):
        key = self.cameras[name][role]["views"][tick - 1]
        self.used[name][role].add(key)
        return self.picture(name, role, key)

    def pair(self, name, tick):
        for i, (role, color) in enumerate(zip(ROLES, (BEFORE, AFTER), strict=True)):
            track = self.cameras[name][role]
            x = 60 + i * 680
            self.text(x, 155, f"Revision {39 + i}", 30, color, True)
            choice = tick - tick % 4
            tool, params = track["replies"][choice]
            reply = "Skip" if tool == "skip" else f"Request {params.get('hold_ms', 100)} ms"
            self.text(x + 320, 158, reply, 24, PAPER, width=214, anchor="mt")
            down = tick in track["down"]
            self.draw.rounded_rectangle((x + 464, 143, x + 639, 189), 9, color if down else LINE)
            self.text(x + 552, 155, "Space down" if down else "Space up", 23, BG if down else PAPER, True, 159, "mt")
            self.canvas.paste(self.frame(name, role, tick), (x, 204))
            self.draw.rectangle((x, 604, x + 639, 608), fill=color)
            self.text(x, 627, f"Last decision   {choice / FPS:.2f} s", 22, MUTED)
            completed = sum(t + 4 <= tick and a[0] == "press_key" for t, a in track["replies"].items())
            label = "1 press delivered" if completed == 1 else f"{completed} presses delivered"
            self.text(x + 640, 627, label, 22, color, True, 320, "rt")

    def detail(self, tick, mode):
        photo = self.frame("count", "candidate", tick)
        self.text(60, 155, "Camera detail   /   2×", 26, MUTED, True)
        self.canvas.paste(photo.crop((130, 35, 450, 252)).resize((640, 434), Image.Resampling.NEAREST), (60, 205))
        example, top, bottom, match, number = (342, 55), (365, 150), (323, 200), (380, 215), (416, 57)

        def mark(point, color):
            x, y = point
            left, center = 60 + 2 * (x - 130), 205 + 2 * (y - 35)
            self.draw.rounded_rectangle((left - 32, center - 32, left + 32, center + 32), 8, outline=color, width=4)

        def chip(frame, point, cx, size, label, color):
            x, y = point
            tile = frame.crop((x - 20, y - 20, x + 20, y + 20)).resize((size, size), Image.Resampling.NEAREST)
            self.canvas.paste(tile, (cx - size // 2, 315))
            self.draw.rectangle((cx - size // 2, 315 + size, cx + size // 2 - 1, 320 + size), fill=color)
            self.text(cx, 346 + size, label, 27, color, True, size + 30, "mt")

        if mode == "shapes":
            for pos in (example, match):
                mark(pos, "#00705c")
            for pos in (top, bottom):
                mark(pos, "#b44a10")
            self.text(768, 217, "Three shapes on the board", 35, PAPER, True, 610)
            for x, spot in ((850, top), (1067, bottom), (1284, match)):
                hit = spot == match
                chip(photo, spot, x, 164, "Match" if hit else "Triangle", AFTER if hit else BEFORE)
        else:
            mark(number, "#00705c")
            self.text(768, 217, "The number beside the question", 35, PAPER, True, 610)
            chip(self.frame("count", "candidate", tick - 1), number, 895, 184, "4.40 s", MUTED)
            chip(photo, number, 1245, 184, "4.45 s", AFTER)
            self.draw.line((1036, 407, 1102, 407), fill=AFTER, width=6)
            self.draw.line([(1081, 385), (1103, 407), (1081, 429)], fill=AFTER, width=6)

    def puzzle_panel(self, decks):
        generator = run_path(str(HERE / "puzzles.py"))
        trials = decks[1]["trials"]
        for i in range(4):
            row = next(t for t in trials if t["layout"]["answer"] == i + 1)
            jpeg = generator["render"](row["layout"], 0)
            assert sha256(jpeg).hexdigest() == row["valid"]["jpegs"][0]
            board = Image.open(BytesIO(jpeg)).convert("RGB").crop((130, 10, 510, 390))
            self.canvas.paste(board.resize((312, 312), Image.Resampling.NEAREST), (60 + i * 336, 145))
        self.text(60, 491, "Generated tests", 24, MUTED, True)
        self.text(808, 491, "Correct taps", 24, MUTED, True, anchor="rt")
        self.text(1380, 491, "Skipped incomplete puzzles", 24, MUTED, True, anchor="rt")
        for i, (deck, color) in enumerate(zip(decks, (BEFORE, AFTER), strict=True)):
            doubled = [t for t in deck["trials"] if t["layout"]["defect"] == "two examples"]
            assert len(doubled) == 8 and all(t["control"]["outcome"] == "withheld" for t in doubled)
            incomplete = deck["totals"]["withheld"] - len(doubled)
            y = 539 + 62 * i
            self.text(60, y, f"Revision {39 + i}", 35, color, True)
            self.text(808, y, f"{deck['totals']['correct']} / 32", 35, color, True, anchor="rt")
            self.text(1380, y, f"{incomplete} / 24", 35, color, True, anchor="rt")

    def results(self):
        for x, label, tint in ((60, "Game", MUTED), (875, "Revision 39", BEFORE), (1350, "Revision 40", AFTER)):
            self.text(x, 193, label, 35, tint, True, anchor="lt" if x == 60 else "rt")
        for i, name in enumerate(self.summary["names"]):
            y = 258 + 131 * i
            self.draw.rectangle((60, y, 1380, y + 117), "#1b3043")
            self.text(89, y + 38, name.upper(), 44, PAPER, True)
            left, right = scores(self.summary["games"][name])
            self.text(875, y + 29, f"{left:,}", 56, BEFORE, True, anchor="rt")
            self.text(1350, y + 29, f"{right:,}", 56, AFTER, True, anchor="rt")
        self.text(60, 567, "Best score visible in two consecutive frames", 29, MUTED)

    def render(self, scene, tick, decks):
        self.canvas = Image.new("RGB", SIZE, BG)
        self.draw = ImageDraw.Draw(self.canvas)
        name, mode = scene["game"], scene["view"]
        tag = name.upper() if name else "PRACTICE RESULTS"
        self.text(60, 28, "SDCP    /    " + tag, 23, AFTER, True, 510)
        if name:
            self.text(720, 28, f"Game time   {tick / FPS:.2f} s", 23, MUTED, anchor="mt")
            speed = "QUARTER SPEED" if scene["copies"] == 4 else "PAUSED"
            if mode in ("shapes", "counter"):
                speed = "REPLAY ANNOTATIONS"
            self.text(1380, 28, speed, 23, MUTED, True, anchor="rt")
        self.text(60, 69, scene["headline"], 48, PAPER, True)
        if mode == "pair":
            self.pair(name, tick)
        elif mode == "puzzles":
            self.puzzle_panel(decks)
        elif mode == "results":
            self.results()
        else:
            self.detail(tick, mode)
        self.draw.line((60, 680, 1380, 680), fill=LINE, width=2)
        self.text(60, 717, scene["caption"], 31, PAPER)
        return self.canvas.tobytes()


def render(benchmarks, output, root):
    sys.path.insert(0, str(benchmarks / "round-entry/one-key"))
    from evidence import Recordings

    summary = read(HERE / "episodes/summary.json")
    plan = pinned(HERE / "registration.json", summary["registration"])
    freeze = pinned(HERE / "freeze.json", plan["freeze"])
    assert plan["names"] == summary["names"] == ["count", "dmissile"]
    assert plan["public_comment"] == summary["public_comment"] and plan["games"] == freeze["games"]
    decks, gestures = trials(summary, freeze)
    cameras = footage(Recordings(benchmarks), root, summary, plan)
    scenes = storyboard(cameras, summary, gestures)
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
                    pixels = renderer.render(scene, tick, decks)
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    files = [f"{name}-{role}.json" for name in ("puzzles", "gestures") for role in ROLES]
    return dict(video=digest(output), summary=digest(HERE / "episodes/summary.json"),
                reports={name: digest(HERE / name) for name in files}, fps=FPS, frames=frames, scenes=scenes,
                original_jpegs={name: {r: sorted(keys) for r, keys in sides.items()}
                                for name, sides in renderer.used.items()})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    with TemporaryDirectory() as folder:
        print(json.dumps(render(args.benchmarks.resolve(), args.output.resolve(), Path(folder)), indent=2))
