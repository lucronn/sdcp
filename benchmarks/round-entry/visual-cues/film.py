"""Render slow, synchronized cuts from the two registered practice cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
previous = run_path(str(HERE.parent / "still-questions/film.py"))
digest, read, pinned, scores, camera = (previous[k] for k in ("digest", "read", "pinned", "scores", "camera"))
FPS, SIZE, ROLES = (previous[k] for k in ("FPS", "SIZE", "ROLES"))
PAPER, MUTED, BG, BEFORE, AFTER, LINE = (previous[k] for k in ("PAPER", "MUTED", "BG", "BEFORE", "AFTER", "LINE"))
TAP, SKIP = previous["TAP"], previous["SKIP"]
COUNT = "7c6445748dbd8bd5e1f5095d63c5a838b7763f98c72919e9b2c2b2c6ffe222b5"
EMPTY = "e79cd2281fdcd5fdb6fe23cc1c818739f488ba944406b6df53e5f8262e41ee83"
ARRIVAL = "319db6822d5f95718ec05e789d155d4de052a77d8b3d4d4bef479c0b8ce43706"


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
    decks = []
    for role in ROLES:
        report = read(HERE / f"boards-{role}.json")
        assert report["generator"] == freeze["source"]["boards.py"] == digest(HERE / "boards.py")
        assert report["notebook"] == summary["players"][role] == freeze["players"][role]["notebook"]
        assert report["seed"] == summary["public_comment"] and len(report["trials"]) == 32
        assert report["totals"]["correct"] == sum(t["valid"]["outcome"] == "correct" for t in report["trials"])
        assert report["totals"]["withheld"] == sum(t["control"]["outcome"] == "withheld" for t in report["trials"])
        decks.append(report)
    assert decks[0]["deck"] == decks[1]["deck"]
    return decks


def storyboard(cameras, summary, decks):
    left, right = (cameras["count"][role] for role in ROLES)
    assert left["views"][375] == right["views"][375] == COUNT
    assert left["replies"][376] == SKIP and right["replies"][376] == TAP
    assert 380 in right["down"] and 380 not in left["down"]
    assert 382 not in right["down"]
    assert all(t["replies"][92] == TAP and 96 in t["down"] for t in (left, right))
    assert len(set(right["views"][374:380])) == 1 and right["views"][373] != COUNT
    assert right["replies"][596] == TAP and 600 in right["down"]
    assert right["views"][703] == "2285f83e4330b815d926f7e36aeb9ed08788b64ab5926077c1f123984d287552"
    assert right["views"][931] == "de66040b6d0e7a1eb19a78430f138f7f52141bc8b9dd3f4fdd6846e2965ce426"
    assert all(a == SKIP for f, a in right["replies"].items() if f > 596)
    assert scores(summary["games"]["count"]) == [1, 3]
    points = summary["games"]["count"]["live"]["candidate"]["scores"]["60"]["records"]
    assert [(r["frame"], r["points"]) for r in points] == [(2, 0), (98, 1), (382, 2), (602, 3)]
    first, second = (cameras["dmissile"][role] for role in ROLES)
    assert set(second["views"][9:78]) == {EMPTY}
    assert first["views"][79] == second["views"][79] == ARRIVAL
    assert second["views"][78] == ARRIVAL
    assert first["replies"][80] == SKIP and second["replies"][80] == TAP
    assert 84 in second["down"] and 84 not in first["down"]
    presses = [f for f, move in second["replies"].items() if f <= 264 and move == TAP]
    assert presses == [4, *range(80, 265, 8)]
    assert all(a == SKIP for f, a in first["replies"].items() if f > 4)
    assert second["views"][255] == "20c55376c8e6fb0954e4ec43b82d5bd1931f6c6e672f1aee142078b06ccdf7e4"
    assert scores(summary["games"]["dmissile"]) == [0, 19]
    records = summary["games"]["dmissile"]["live"]["candidate"]["scores"]["60"]["records"]
    for tick, points in ((256, 1), (888, 3), (984, 19)):
        assert max(r["points"] for r in records if r["frame"] <= tick) == points
    assert [t for t in range(888, 985, 4) if second["replies"][t] == TAP] == list(range(888, 985, 8))
    assert all(t["totals"]["withheld"] == 32 for t in decks)
    assert [t["totals"]["correct"] for t in decks] == [0, 32]
    scenes = []

    def pause(name, tick, seconds, headline, caption, view="pair"):
        scenes.append(dict(game=name, first=tick, last=tick, copies=round(seconds * FPS),
                           headline=headline, caption=caption, view=view))

    def slow(name, start, end, speed, headline, caption, view="pair"):
        scenes.append(dict(game=name, first=start, last=end, copies=speed,
                           headline=headline, caption=caption, view=view))

    pause("dmissile", 4, 5, "Two players. One button. When should they use it?",
          "Tap to launch. Hold to turn. Both versions of SDCP press Space to start the game.")
    pause("dmissile", 76, 5, "The screen has barely moved.",
          "After the title disappears, revision 41 gives up looking. Revision 42 keeps watching.")
    pause("dmissile", 80, 6, "A tiny red line appears at the top.",
          "The camera sees a change at 3.95 seconds. Both players receive the pictures at 4.00 seconds.", "arrival")
    slow("dmissile", 79, 90, 10, "The new player launches.",
         "Watch the blue launcher near the bottom. Space goes down on the right at 4.20 seconds.")
    slow("dmissile", 91, 230, 2, "Watch the blue missile on the right.",
         "The player taps every 0.40 seconds. That gives the missile a curve. It still needs better aim.")
    slow("dmissile", 231, 256, 5, "The missile reaches a target.",
         "Watch the top of the screen. The score changes when the red block disappears.")
    pause("dmissile", 256, 5, "One hit. I’ll take it.",
          "The zoom shows the same part of the screen at the same moment in both runs.", "impact")
    pause("dmissile", 888, 5, "Skip ahead to 44.40 seconds.",
          "The score on the right is three. Watch what happens to the multiplier just below it.", "zoom")
    slow("dmissile", 888, 984, 3, "The score jumps from 3 to 19.",
         "The same short taps carry the missile through a group of targets. The multiplier reaches four.", "zoom")
    pause("count", 200, 5, "Next I gave SDCP a harder question. One plus two.",
          "Both players scored on the first question. Then the game asked for two kinds of shapes.")
    pause("count", 200, 7.5, "Count every triangle and every diamond.",
          "The two shapes beside the question are examples. The pink square counts for nothing.", "shapes")
    pause("count", 372, 5, "The counter is at two. Both players wait.",
          "The only way to answer is to press Space when the counter reaches the right number.")
    slow("count", 373, 376, 20, "Watch the number beside the question.",
         "Each game frame lasts 50 milliseconds. Both players get the next four pictures together.")
    pause("count", 376, 6, "They see three at the same time.",
          "Revision 41 can read one example. Revision 42 finds both shapes and asks to tap Space.")
    slow("count", 377, 382, 20, "A request takes another turn to reach the game.",
         "Space goes down on the right at 19.00 seconds. Watch the score at the top left.")
    pause("count", 382, 5, "The new answer earns a point.",
          "The next picture confirms the score. The old player is still waiting.")
    pause("count", 448, 5, "The game marks both answers.",
          "The same question produced two different outcomes. Only the new player submitted an answer.")
    pause("count", 604, 5, "Two diamonds earn a third point.",
          "The next question has one example. The new player counts two diamonds and taps again.")
    pause("count", 704, 6, "I taught it to read two examples.",
          "The game has an excellent sense of timing. The next question has three.")
    pause("count", 932, 5, "Three squares. One unanswered question.",
          "The game shows the answer after time runs out. Revision 42 finishes with three points.")
    pause(None, 0, 8, "What if I move the shapes around?",
          "I drew 32 new puzzles and 32 invalid ones after fixing both players. These are generated tests.", "puzzles")
    pause(None, 0, 7, "How many points did they score in a minute?",
          "These are local practice points. Kaggle runs the leaderboard games separately.", "results")
    return scenes


class Renderer(previous["Renderer"]):
    def pair(self, name, tick, zoom):
        for i, (role, color) in enumerate(zip(ROLES, (BEFORE, AFTER), strict=True)):
            track = self.cameras[name][role]
            x = 60 + i * 680
            self.text(x, 155, f"Revision {41 + i}", 30, color, True)
            choice = tick - tick % 4
            tool, params = track["replies"][choice]
            reply = "Skip" if tool == "skip" else f"Tap {params.get('hold_ms', 100)} ms"
            self.text(x + 320, 158, reply, 24, PAPER, width=214, anchor="mt")
            down = tick in track["down"]
            self.draw.rounded_rectangle((x + 464, 143, x + 639, 189), 9, color if down else LINE)
            self.text(x + 552, 155, "Space down" if down else "Space up", 23, BG if down else PAPER, True, 159, "mt")
            photo = self.frame(name, role, tick)
            if zoom:
                photo = photo.crop((128, 5, 512, 245)).resize((640, 400), Image.Resampling.NEAREST)
            self.canvas.paste(photo, (x, 204))
            self.draw.rectangle((x, 604, x + 639, 608), fill=color)
            self.text(x, 627, f"Last decision   {choice / FPS:.2f} s", 22, MUTED)
            completed = sum(t + 4 <= tick and a[0] == "press_key" for t, a in track["replies"].items())
            label = "1 press delivered" if completed == 1 else f"{completed} presses delivered"
            self.text(x + 640, 627, label, 22, color, True, 320, "rt")

    def detail(self, tick, mode):
        if mode == "impact":
            for i, (role, accent) in enumerate(zip(ROLES, (BEFORE, AFTER), strict=True)):
                x = 60 + 680*i
                self.text(x, 155, f"Revision {41+i}", 31, accent, True)
                photo = self.frame("dmissile", role, tick)
                crop = photo.crop((126, 0, 446, 210)).resize((640, 420), Image.Resampling.NEAREST)
                self.canvas.paste(crop, (x, 211))
                self.draw.rounded_rectangle((x+5, 222, x+77, 288), 8, outline="#006c58", width=4)
                self.draw.rectangle((x, 631, x+639, 635), fill=accent)
            return
        if mode == "arrival":
            for x, frame, title, accent in ((60, 76, "3.80 s     Before", BEFORE), (740, 80, "4.00 s     Next turn", AFTER)):
                photo = self.frame("dmissile", "candidate", frame)
                self.text(x, 158, title, 32, accent, True)
                crop = photo.crop((363, 0, 491, 78)).resize((640, 390), Image.Resampling.NEAREST)
                self.canvas.paste(crop, (x, 220))
                if frame == 80:
                    self.draw.rounded_rectangle((x+402, 248, x+533, 316), 9, outline="#006c58", width=5)
            self.text(60, 629, "Top edge of the playfield, enlarged 5×", 24, MUTED)
            return
        photo = self.frame("count", "candidate", tick)
        self.text(60, 153, "The board", 29, PAPER, True)
        self.text(762, 153, "The question", 29, PAPER, True)
        art = photo.crop((136, 111, 476, 341)).resize((646, 437), Image.Resampling.NEAREST)
        self.canvas.paste(art, (60, 207))
        header = photo.crop((132, 34, 458, 78)).resize((616, 84), Image.Resampling.NEAREST)
        self.canvas.paste(header, (762, 207))
        for x, y in ((301, 280), (434, 311), (256, 211)):
            cx, cy = 60 + round(1.9*(x-136)), 207 + round(1.9*(y-111))
            self.draw.rounded_rectangle((cx-35, cy-35, cx+35, cy+35), 8, outline="#00705c", width=4)
        # Use both triangle crops so every counted item is visible.
        for x, px, py in ((762, 301, 280), (884, 434, 311), (1080, 256, 211)):
            chip = photo.crop((px-18, py-18, px+18, py+18)).resize((114, 114), Image.Resampling.NEAREST)
            self.canvas.paste(chip, (x, 358))
        self.text(880, 512, "2 triangles", 28, PAPER, True, 216, "mt")
        self.text(1137, 512, "1 diamond", 28, PAPER, True, 164, "mt")
        self.text(1038, 387, "+", 49, MUTED, True, anchor="mt")
        self.text(1232, 387, "=", 49, MUTED, True, anchor="mt")
        self.text(1332, 361, "3", 123, AFTER, True, anchor="mt")
        self.text(1332, 512, "Answer", 28, AFTER, True, anchor="mt")

    def puzzle_panel(self, decks):
        for i, (key, label) in enumerate((("correct", "Stopped on the right number"),
                                         ("withheld", "Skipped an invalid question"))):
            y = 160 + i * 261
            self.text(60, y, label, 35, PAPER, True)
            for j, (deck, color) in enumerate(zip(decks, (BEFORE, AFTER), strict=True)):
                n = deck["totals"][key]
                top = y + 70 + j * 75
                self.text(60, top, f"Revision {41 + j}", 28, color, True)
                for k in range(32):
                    x = 296 + k * 28
                    self.draw.rectangle((x, top-2, x+23, top+33), color if k < n else LINE)
                self.text(1380, top-4, f"{n} / 32", 37, color, True, anchor="rt")

    def results(self):
        for x, label, tint in ((60, "Game", MUTED), (875, "Revision 41", BEFORE), (1350, "Revision 42", AFTER)):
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
            speed = "PAUSED" if scene["first"] == scene["last"] else f'{scene["copies"]}× SLOWER'
            if mode == "zoom":
                speed = "CLOSE-UP    /    " + speed
            if mode in ("shapes", "arrival", "impact"):
                speed = "REPLAY ANNOTATIONS"
            self.text(1380, 28, speed, 23, MUTED, True, anchor="rt")
        self.text(60, 69, scene["headline"], 48, PAPER, True)
        if mode in ("pair", "zoom"):
            self.pair(name, tick, mode == "zoom")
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
    decks = trials(summary, freeze)
    cameras = footage(Recordings(benchmarks), root, summary, plan)
    scenes = storyboard(cameras, summary, decks)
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
    files = [f"boards-{role}.json" for role in ROLES]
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
