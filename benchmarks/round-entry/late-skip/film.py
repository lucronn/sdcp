"""Show the two recorded COUNT cameras, the missed turn and the replay comparisons."""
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
digest, read, pinned = (previous[k] for k in ("digest", "read", "pinned"))
FPS, SIZE, ROLES = (previous[k] for k in ("FPS", "SIZE", "ROLES"))
PAPER, MUTED, BG, BEFORE, AFTER, LINE = (previous[k] for k in ("PAPER", "MUTED", "BG", "BEFORE", "AFTER", "LINE"))
TAP, SKIP = previous["TAP"], previous["SKIP"]
COLORS = (BEFORE, AFTER)


def camera(folder, card):
    """Reassemble the complete clock, including the pictures delivered as history at 4.80 s."""
    previous["verify_files"](folder, card["evidence"])
    turns = map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
    requests = map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines())
    views, down, replies = [], set(), {}
    actions, wires = sha256(), sha256()
    for row, packet, picture in zip(turns, requests, read(folder / "pictures.json"), strict=True):
        tick = row["frame"]
        assert packet["frame"] == picture["frame"] == tick
        assert len(packet["history"]) == (4 if tick == 96 else 0) and len(picture["recent"]) == 4
        for t, key in packet["history"] + picture["recent"]:
            assert t == (len(views) + 1) / FPS
            views.append(key)
        assert len(views) == tick and picture["image"] == views[-1]
        for part in packet["fields"]["program"]:
            if part["keys"]:
                assert part["keys"] == ["Space"]
                down.update(range(part["start_frame"], part["end_frame"]))
        assert picture["held"]["keys"] == (["Space"] if tick in down else [])
        if tick == 96:
            assert packet["fields"]["last_action"] == card["late_skip"]["receipt"]
        if tick == 100:
            assert packet["fields"]["last_action"] == card["after_gap"]["receipt"]
        replies[tick] = [row["tool"], row["params"]]
        actions.update(json.dumps(replies[tick], sort_keys=True).encode() + b"\n")
        wires.update(bytes.fromhex(packet["wire_sha256"]))
    assert list(replies) == [f for f in range(4, 1200, 4) if f != 92]
    assert card["replay"] == dict(matching=len(replies), replies=actions.hexdigest(),
                                  ordered_requests=wires.hexdigest())
    assert card["ordered_requests"] == wires.hexdigest()
    assert replies[4] == TAP and replies[88] == SKIP
    ack = card["late_skip"]["receipt"]
    assert ack["ok"] and ack["tool"] == "skip" and ack["frame"] == 96 and ack["wall_latency_s"] >= .25
    return dict(views=views, down=down, replies=replies)


def footage(reader, root, live, lock):
    assert live["game"] == "count" and live["seed"] == lock["case"]["seed"] and live["seconds"] == 60
    assert lock["delay"] == live["delay"] == dict(tool="skip", issued_frame=88, sleep_ms=250, effective_frame=96)
    archive = HERE / "live-pictures.tar.xz"
    assert digest(archive) == live["archive"]["sha256"]
    assert reader.restore(archive, ROLES, root / "count") == live["archive"]["pictures"]
    tracks = {}
    for role in ROLES:
        card = live["players"][role]
        assert card["notebook"] == lock["players"][role]["notebook"]
        tracks[role] = camera(root / "count" / role, card)
    left, right = (tracks[r] for r in ROLES)
    first = next((f for f in left["replies"] if left["replies"][f] != right["replies"][f]), None)
    changed = next((f for f, pair in enumerate(zip(left["views"], right["views"], strict=True), 1)
                    if pair[0] != pair[1]), None)
    assert first == live["comparison"]["first_difference"] == 96
    assert changed == live["comparison"]["first_different_picture"] == 101
    assert live["comparison"]["matched_pictures"] == 100
    return {"count": tracks}


def measurements(lock):
    """Recount each chart from the individual matching decisions in both reports."""
    single, repeated = [], []
    for role in ROLES:
        once = read(HERE / f"skip-{role}.json")
        twice = read(HERE / f"repeat-{role}.json")
        assert once["notebook"] == twice["notebook"] == lock["players"][role]["notebook"]
        sample, recovered = {}, []
        for delay in ("199", "200"):
            rows = {name: tests[delay] for name, tests in once["games"].items() if delay in tests}
            sample[delay] = {n: (r["request"], r["next_press"]) for n, r in rows.items()}
            matches = sum(r["first_difference"] is None for r in rows.values())
            assert once["totals"][delay] == dict(cases=len(rows), matches=matches)
            assert all(r["delivery"] == r["request"] + (4 if delay == "199" else 8) for r in rows.values())
            recovered.append(matches)
        assert sample["199"] == sample["200"] and len(sample["200"]) == 13
        single.append(recovered)
        pairs = twice["cases"]
        assert len(pairs) == 23 and sum(r["active_through_both"] for r in pairs) == 4
        design = [(r["game"], r["delays_ms"], r["request"], r["delivery"], r["next_press"]) for r in pairs]
        if role == "parent":
            baseline = sample, design
        else:
            assert (sample, design) == baseline
        made = sum(r["last_match"] is not None and r["last_match"] >= r["next_press"] for r in pairs)
        complete = sum(r["first_difference"] is None for r in pairs)
        assert made == twice["totals"]["next_press"] and complete == twice["totals"]["complete"]
        assert all(r["first_difference"] or r["last_match"] == 1196 for r in pairs)
        completed = []
        for delays, count in (([200, 200], 13), ([200, 400], 10)):
            cases = [row for row in pairs if row["delays_ms"] == delays]
            assert len(cases) == count
            completed.append(sum(row["first_difference"] is None for row in cases))
        repeated.append(completed)
    return dict(single=single, repeated=repeated)


def storyboard(cameras, live, tests):
    parent, candidate = (cameras["count"][role] for role in ROLES)
    for track in (parent, candidate):
        assert track["views"][9:88] == [previous["ZERO"]] * 79
        assert track["views"][88:100] == [previous["ONE"]] * 12
        assert 96 not in track["down"]
    assert parent["replies"][96] == SKIP and candidate["replies"][96] == TAP
    assert parent["views"][151] == previous["ERROR"]
    assert candidate["views"][151] == "e9bb7e85f7c2e4f90e31bba2bf3e2e9e11468098ff49c42fcece5183c66b88a7"
    assert {f for f in candidate["down"] if f > 10} == {100, 101}
    assert all(f < 10 for f in parent["down"])
    press = live["players"]["candidate"]["after_gap"]
    assert press["receipt"]["frame"] == 100 and press["receipt"]["ok"] and press["keys_at_delivery"] == ["Space"]
    old, new = (live["players"][role]["scores"]["60"] for role in ROLES)
    assert old["points"] == 0 and new["points"] == 1 and new["frame"] == 102
    assert tests["single"][0] == [13, 0]
    scenes = []

    def pause(view, tick, seconds, headline, caption):
        scenes.append(dict(view=view, first=tick, last=tick, copies=round(seconds * FPS),
                           headline=headline, caption=caption))

    def slow(view, first, last, headline, caption):
        scenes.append(dict(view=view, first=first, last=last, copies=FPS,
                           headline=headline, caption=caption))

    pause("pair", 12, 5.5, "Can SDCP miss a turn and still score?",
          "Both players have to stop the counter when it shows how many diamonds are on the board.")
    pause("shapes", 12, 6, "One diamond. Tap Space when the counter says one.",
          "The diamond beside the question is the example. Only one of the three shapes matches.")
    pause("pair", 88, 5, "I delayed both replies by a quarter of a second.",
          "At 4.40 s both players see zero and wait. Normally they would get another look at 4.60 s.")
    pause("counter", 89, 5, "The game keeps running.",
          "The counter turns to one at 4.45 s. Neither player has seen the new picture yet.")
    slow("gap", 89, 96, "Watch the counter while the reply is in transit.",
         "The game takes a picture every 50 ms. The players normally get four at a time.")
    pause("gap", 96, 4, "Both players finally see one.",
          "At 4.80 s the game confirms the delayed replies and sends all eight pictures together.")
    pause("pair", 96, 6, "How do they handle the missing turn?",
          "Revision 40 stops when a turn is missing. Revision 41 checks the pictures and the key state.")
    slow("pair", 97, 99, "Revision 41 has requested a tap.",
         "The tap takes another 200 ms to reach the game.")
    pause("pair", 100, 4.5, "Space goes down on the right.",
          "The game confirms a 100 ms tap. It took this picture just before applying the press.")
    pause("score", 102, 5, "Two pictures confirm the point.",
          "The score on the right changed at 5.05 s. It still reads one at 5.10 s.")
    pause("pair", 152, 5, "Revision 40 lets the answer go by.",
          "The game shows the same answer on both sides. Only the player on the right submitted it.")
    pause("single", 0, 8, "One missed turn cost revision 40 all 13 presses.",
          "I simulated one delay per recording and checked who made the next press on time.")
    pause("repeated", 0, 8, "What if two replies in a row run late?",
          "I checked the next press and every later move. Four tests kept Space down across both delays.")
    pause("result", 0, 6, "How many points did the players earn?",
          "Revision 41 recovered in time to score once. It never answered the second question.")
    return scenes


class Renderer(previous["Renderer"]):
    def pair(self, tick, score):
        for i, (role, color) in enumerate(zip(ROLES, COLORS, strict=True)):
            x = 60 + i * 680
            track = self.cameras["count"][role]
            last = max(f for f in track["replies"] if f <= tick)
            action = track["replies"][last]
            assert action in (TAP, SKIP)
            self.text(x, 155, f"Revision {40 + i}", 30, color, True)
            self.text(x + 320, 158, "Skip" if action == SKIP else "Tap 100 ms", 24, anchor="mt")
            down = tick in track["down"]
            self.draw.rounded_rectangle((x + 464, 143, x + 639, 189), 9, color if down else LINE)
            self.text(x + 552, 155, "Space down" if down else "Space up", 23, BG if down else PAPER, True, 159, "mt")
            photo = self.frame("count", role, tick)
            self.canvas.paste(photo, (x, 204))
            self.draw.rectangle((x, 604, x + 639, 608), fill=color)
            self.text(x, 625, f"Last decision   {last / FPS:.2f} s", 23, MUTED)
            new_pictures = 8 if last == 96 else 4
            self.text(x + 640, 625, f"{new_pictures} new pictures", 23, color, True, 304, "rt")
            if score:
                crop = photo.crop((129, 10, 157, 38)).resize((98, 98), Image.Resampling.NEAREST)
                self.canvas.paste(crop, (x + 16, 217))
                self.draw.rounded_rectangle((x + 129, 214, x + 157, 242), 5, outline="#134158", width=3)
                self.text(x + 65, 323, "Score", 22, BG, True, 110, "mt")
            elif tick <= 100:
                self.draw.rounded_rectangle((x + 399, 244, x + 433, 279), 5, outline="#00705c", width=3)

    def gap(self, tick):
        last = max(f for f in self.cameras["count"]["parent"]["replies"] if f <= tick)
        for x, name, frame, color in ((60, "Game screen", tick, AFTER), (740, "Last view for both players", last, BEFORE)):
            self.text(x, 159, name, 29, color, True)
            self.text(x + 640, 160, f"{frame / FPS:.2f} s", 27, PAPER, True, anchor="rt")
            camera = self.frame("count", "parent", frame)
            crop = camera.crop((320, 35, 448, 89)).resize((640, 270), Image.Resampling.NEAREST)
            self.canvas.paste(crop, (x, 209))
            self.draw.rounded_rectangle((x + 403, 243, x + 560, 391), 12, outline="#00705c", width=6)
        self.draw.line((150, 542, 1290, 542), fill=LINE, width=7)
        current = 150 + round((tick - 88) * 1140 / 8)
        self.draw.line((150, 542, current, 542), fill=AFTER, width=7)
        for f in range(88, 97):
            x = 150 + round((f - 88) * 1140 / 8)
            tint = AFTER if f <= tick else MUTED
            if f == 92:
                self.draw.line((x - 11, 531, x + 11, 553), fill=BEFORE, width=7)
                self.draw.line((x - 11, 553, x + 11, 531), fill=BEFORE, width=7)
            else:
                radius = 11 if f % 4 == 0 else 6
                self.draw.ellipse((x - radius, 542 - radius, x + radius, 542 + radius), fill=tint)
            if f % 4 == 0:
                label = {88: "Skip sent", 92: "Missed turn", 96: "Update arrives"}[f]
                self.text(x, 577, f"{f / FPS:.2f} s", 25, MUTED, anchor="mt")
                self.text(x, 615, label, 26, BEFORE if f == 92 else tint, True, 255, "mt")
        self.draw.ellipse((current - 17, 525, current + 17, 559), outline=PAPER, width=3)

    def bars(self, mode, results):
        if mode == "single":
            labels = (("One 199 ms delay", 13), ("One 200 ms delay", 13))
        else:
            labels = (("Two 200 ms delays", 13), ("A 200 ms delay followed by a 400 ms delay", 10))
        for i, (title, total) in enumerate(labels):
            y = 169 + i * 247
            self.text(60, y, title, 32, PAPER, True)
            for j, color in enumerate(COLORS):
                value = results[j][i]
                top = y + 64 + j * 65
                self.text(60, top, f"Revision {40 + j}", 29, color, True)
                self.draw.rectangle((293, top, 1142, top + 29), fill=LINE)
                if value:
                    self.draw.rectangle((293, top, 292 + round(850 * value / total), top + 29), fill=color)
                self.text(1378, top - 5, f"{value} / {total}", 37, color, True, anchor="rt")

    def result(self):
        self.text(60, 175, "Best confirmed score in one minute of COUNT", 31, MUTED)
        for i, (role, color) in enumerate(zip(ROLES, COLORS, strict=True)):
            player = self.summary["players"][role]
            x = 60 + i * 680
            self.draw.rectangle((x, 255, x + 639, 623), "#1b3043")
            self.draw.rectangle((x, 255, x + 639, 261), color)
            self.text(x + 320, 305, f"Revision {40 + i}", 37, color, True, anchor="mt")
            self.text(x + 320, 382, str(player["scores"]["60"]["points"]), 140, PAPER, True, anchor="mt")
            label = "Started the game" if i == 0 else "Started and answered once"
            self.text(x + 320, 552, label, 28, MUTED, anchor="mt")

    def render(self, scene, tick, tests):
        self.canvas = Image.new("RGB", SIZE, BG)
        self.draw = ImageDraw.Draw(self.canvas)
        view = scene["view"]
        tag = "REPLAY TESTS" if view in tests else "PRACTICE RESULT"
        if tick:
            tag = "COUNT"
        self.text(60, 28, "SDCP    /    " + tag, 23, AFTER, True)
        if tick:
            self.text(720, 28, f"Game time   {tick / FPS:.2f} s", 23, MUTED, anchor="mt")
            mode = "20× SLOWER" if scene["first"] != scene["last"] else "PAUSED"
            if view in ("shapes", "counter"):
                mode = "CAMERA DETAIL"
            self.text(1380, 28, mode, 23, MUTED, True, anchor="rt")
        self.text(60, 69, scene["headline"], 48, PAPER, True)
        if view in ("pair", "score"):
            self.pair(tick, view == "score")
        elif view in ("shapes", "counter"):
            self.detail(tick, view)
        elif view == "gap":
            self.gap(tick)
        elif view in tests:
            self.bars(view, tests[view])
        else:
            assert view == "result"
            self.result()
        self.draw.line((60, 680, 1380, 680), fill=LINE, width=2)
        self.text(60, 717, scene["caption"], 31, PAPER)
        return self.canvas.tobytes()


def render(benchmarks, output, root):
    sys.path.insert(0, str(benchmarks / "round-entry/one-key"))
    from evidence import Recordings

    live = read(HERE / "live.json")
    lock = pinned(HERE / "freeze.json", live["freeze"])
    cameras = footage(Recordings(benchmarks), root, live, lock)
    tests = measurements(lock)
    scenes = storyboard(cameras, live, tests)
    renderer = Renderer(benchmarks.parent / "site/fonts", root, cameras, live)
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
                    pixels = renderer.render(scene, tick, tests)
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    files = [f"{name}-{role}.json" for name in ("skip", "repeat") for role in ROLES]
    return dict(video=digest(output), summary=digest(HERE / "live.json"), archive=live["archive"]["sha256"],
                reports={name: digest(HERE / name) for name in files}, fps=FPS, frames=frames, scenes=scenes,
                original_jpegs={role: sorted(keys) for role, keys in renderer.used["count"].items()})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    with TemporaryDirectory() as folder:
        print(json.dumps(render(args.benchmarks.resolve(), args.output.resolve(), Path(folder)), indent=2))
