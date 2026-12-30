"""Recreate the slow-motion comparison from the two ordinary-timing pairs."""
from argparse import ArgumentParser
from bisect import bisect_right
import json
from math import hypot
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


def footage(reader, root, summary, choices):
    tracks = {}
    assert choices["player"] == summary["players"]["candidate"]
    for row in summary["ordinary"]:
        name = row["game"]
        source = HERE / "episodes" / name / "0"
        assert digest(source / "capture.json") == row["capture"]
        result = read(source / "capture.json")
        archive = source / "pictures.tar.xz"
        assert digest(archive) == row["archive"]
        assert reader.restore(archive, ROLES, root / name) == result["archive"]["pictures"]
        tracks[name] = {}
        for role in ROLES:
            player = result["players"][role]
            assert player["notebook"] == summary["players"][role]
            assert row["points"][role] == player["scores"]["60"]["points"]
            track = STYLE["camera"](root / name / role, player)
            track["requests"] = {f: a[1]["hold_ms"] for f, a in track["replies"].items() if a[0] == "press_key"}
            tracks[name][role] = track
        trial, = [t for t in choices["trials"] if t["game"] == name and t["delay_ms"] == 0]
        assert tracks[name]["candidate"]["requests"] == {d["frame"]: d["hold_ms"] for d in trial["presses"]}
        assert set(tracks[name]["parent"]["requests"].values()) == {100}
        assert result["comparison"]["first_difference"] == 20
        tracks[name]["samples"] = {s["hold_ms"]: s for s in trial["samples"]}
        tracks[name]["targets"] = {s["frame"]: s for s in trial["single_targets"]}
    assert tracks["throwm"]["candidate"]["requests"][244] == 750
    assert tracks["throwm"]["candidate"]["requests"][264] == 600
    assert tracks["mortar"]["candidate"]["requests"][904] == 1000
    return tracks


def storyboard():
    scenes = []

    def shot(name, start, end, copies, headline, caption, mode="pair"):
        scenes.append(dict(game=name, first=start, last=end, copies=copies, headline=headline,
                           caption=caption, mode=mode))

    def freeze(game, tick, seconds, headline, caption, mode="pair"):
        shot(game, tick, tick, round(seconds * FPS), headline, caption, mode)

    freeze("throwm", 244, 5, "One button. How do you aim?",
           "I gave both players the same controls. They get a new look every 0.2 seconds.")
    shot("throwm", 245, 280, 3, "Watch the yellow shots",
           "The old player taps for 100 ms. The new one holds for 750 ms.")
    freeze("throwm", 4, 5, "The instructions give away half the answer",
           "Hold to set the angle. Release to shoot. The game leaves out how long to hold.")
    shot("throwm", 12, 47, 4, "The first two shots",
         "Both start with a tap. On the right, SDCP waits to see the shot, then tries 400 ms.")
    freeze("throwm", 60, 7, "What changed when I held longer?",
           "The arrows show which way the shot moved in the first 0.2 seconds after release.", "samples")
    freeze("throwm", 244, 7, "A target appears high on the left",
           "The dotted line shows the closest direction SDCP found. It picked a 750 ms hold.", "direction")
    shot("throwm", 244, 263, 4, "The game keeps moving while the key is down",
         "Look at the blue player on the right. It is already higher.")
    freeze("throwm", 264, 5, "The next shot needs a shallower angle",
           "The player moved up. The target moved down. SDCP shortens the hold to 600 ms.", "direction")
    shot("throwm", 265, 313, 3, "Same button, different angle",
         "The target drops. Watch the score in the upper left of each game.")
    freeze("mortar", 4, 4.5, "A second game uses the same key",
           "This time the instructions say the hold changes distance.")
    freeze("mortar", 160, 7, "SDCP measures how wide each shot gets",
           "SDCP measures a half-size image. The one-second shot is three times as wide as the tap.", "samples")
    shot("mortar", 896, 941, 2, "The old player is already on its next round",
         "The score resets in the top left. The best score stays in the top right.")
    shot("mortar", 942, 967, 5, "Follow the wide shot on the right",
         "The cluster disappears. SDCP goes from 4 points to 20.")
    freeze("mortar", 967, 4, "Both players had one minute",
           "I counted the best score that stayed visible for two consecutive frames.")
    freeze("", 0, 8, "Seven wins. One loss too many.",
           "All three losses came in MORTAR. I set a limit of two, so revision 44 stays the candidate.", "results")
    return scenes


class Renderer(STYLE["Renderer"]):
    def pair(self, game, tick):
        for i, (role, color) in enumerate(zip(ROLES, (BEFORE, AFTER), strict=True)):
            x = 60 + i * 680
            track = self.cameras[game][role]
            self.text(x, 157, f"SDCP  {44 + i}", 28, color, True)
            requests = list(track["requests"])
            request = requests[bisect_right(requests, tick) - 1]
            hold = track["requests"][request]
            self.text(x + 320, 158, f"Last press   {hold} ms", 25, PAPER, True, 259, "mt")
            held = tick in track["down"]
            self.draw.rounded_rectangle((x + 467, 144, x + 639, 189), 10, color if held else LINE)
            self.text(x + 553, 155, "Space down" if held else "Space up", 23, BG if held else PAPER, True, 162, "mt")
            image = self.frame(game, role, tick)
            self.canvas.paste(image, (x, 205))
            self.draw.rectangle((x, 605, x + 639, 610), color)
            self.text(x, 629, f"Press requested at {request / FPS:.2f} s", 23, MUTED)
            self.text(x + 640, 629, f"{tick / FPS:.2f} s", 24, color, True, anchor="rt")

    def arrow(self, x, y, dx, dy, color, width=5):
        length = hypot(dx, dy)
        u, v = dx / length, dy / length
        a, b = x + dx, y + dy
        self.draw.line((x, y, a - 8 * u, b - 8 * v), color, width)
        self.draw.polygon([(a, b), (a - 17 * u + 9 * v, b - 17 * v - 9 * u),
                           (a - 17 * u - 9 * v, b - 17 * v + 9 * u)], color)

    def samples(self, game):
        angle = game == "throwm"
        holds = (100, 400, 600) if angle else (100, 400, 700, 1000)
        width = 420 if angle else 312
        for i, hold in enumerate(holds):
            sample = self.cameras[game]["samples"][hold]
            tick = sample["release"] + 4
            image = self.frame(game, "candidate", tick)
            x = 60 + i * ((1320 - width) // (len(holds) - 1))
            center = x + width // 2
            self.text(center, 168, f"{hold} ms", 39, PAPER, True, anchor="mt")
            length = 140 if angle else 104
            left = round(2 * sample["x"]) - length // 2
            top = round(2 * sample["y"]) - 48
            crop = image.crop((left, top, left + length, top + 96))
            self.canvas.paste(crop.resize((width, 288), Image.Resampling.NEAREST), (x, 241))
            if angle:
                dx, dy = sample["dx"], sample["dy"]
                self.arrow(center + 38, 385, 23 * dx, 23 * dy, "#005a4b", 6)
                label = "Down" if dy > 0 else "Up" if dy < 0 else "Level"
            else:
                extent = 3 * sample["width"]
                label = f"{sample['width']} pixels wide"
                self.draw.line((center - extent, 452, center + extent, 452), "#005a4b", 4)
                for edge in (center - extent, center + extent):
                    self.draw.line((edge, 442, edge, 462), "#005a4b", 4)
            self.text(center, 555, label, 32, AFTER, True, width, "mt")
            self.text(center, 613, f"Camera at {tick / FPS:.2f} s", 23, MUTED, anchor="mt")

    def direction(self, tick):
        samples = self.cameras["throwm"]["samples"]
        chosen = self.cameras["throwm"]["candidate"]["requests"][tick]
        self.text(60, 161, "Five measured directions", 31, PAPER, True)
        self.draw.rounded_rectangle((60, 224, 700, 623), 16, "#1b3043")
        for hold in sorted(samples):
            sample = samples[hold]
            dx, dy = sample["dx"], sample["dy"]
            factor = 226 / hypot(dx, dy)
            color = AFTER if hold == chosen else MUTED
            self.arrow(532, 439, dx * factor, dy * factor, color, 7 if hold == chosen else 3)
            self.text(505 + dx * factor, 427 + dy * factor, f"{hold} ms", 24, color, hold == chosen, anchor="rt")
        self.draw.ellipse((521, 428, 543, 450), fill=AFTER)
        self.text(740, 161, f"SDCP 45 chose {chosen} ms", 31, AFTER, True)
        self.canvas.paste(self.frame("throwm", "candidate", tick), (740, 224))
        event = self.cameras["throwm"]["targets"][tick]
        assert event["hold_ms"] == chosen
        x, y = event["source"]
        tx, ty = event["target"]
        vector = samples[chosen]
        dx, dy = vector["dx"], vector["dy"]
        scale = hypot(tx - x, ty - y) / hypot(dx, dy)
        for i in range(3, 23):
            cx = 740 + 2 * (x + dx * scale * i / 25)
            cy = 224 + 2 * (y + dy * scale * i / 25)
            self.draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill="#00725e")
        for cx, cy in ((740 + 2 * tx, 224 + 2 * ty), (740 + 2 * x, 224 + 2 * y)):
            self.draw.ellipse((cx - 21, cy - 21, cx + 21, cy + 21), outline="#00725e", width=3)
        self.draw.rectangle((740, 624, 1379, 629), AFTER)

    def results(self):
        for x, label in ((87, "Game"), (724, "SDCP 44"), (1005, "SDCP 45"), (1344, "Difference")):
            self.text(x, 166, label, 27, MUTED, True, anchor="lt" if x == 87 else "rt")
        for i, row in enumerate(self.summary["ordinary"]):
            y = 220 + 115 * i
            self.draw.rounded_rectangle((60, y, 1380, y + 101), 11, "#1b3043")
            self.text(86, y + 30, row["game"].upper(), 40, PAPER, True)
            for x, role, color in ((724, "parent", BEFORE), (1005, "candidate", AFTER)):
                self.text(x, y + 25, str(row["points"][role]), 49, color, True, anchor="rt")
            self.text(1344, y + 25, f"{row['delta']:+d}", 49, PAPER, True, anchor="rt")
        self.text(60, 468, "Best points in one minute at ordinary speed", 25, MUTED)
        total = self.summary["totals"]
        self.text(60, 557, "All ten pairs", 33, PAPER, True)
        self.text(60, 620, "I repeated both games with four different delays on the first shot.", 25, MUTED)
        for i, (key, color) in enumerate(zip(("wins", "ties", "losses"), (AFTER, MUTED, BEFORE), strict=True)):
            self.text(515 + i * 305, 545, f"{total[key]} {key}", 46, color, True)

    def render(self, scene, tick):
        self.canvas = Image.new("RGB", SIZE, BG)
        self.draw = ImageDraw.Draw(self.canvas)
        mode, game = scene["mode"], scene["game"]
        self.text(60, 27, "SDCP    /    LOCAL PRACTICE", 24, AFTER, True)
        self.text(720, 27, game.upper(), 24, MUTED, anchor="mt")
        speed = "PAUSED" if scene["first"] == scene["last"] else f"{scene['copies']}× SLOWER"
        self.text(1380, 27, "RESULTS" if mode == "results" else speed, 23, MUTED, True, anchor="rt")
        self.text(60, 70, scene["headline"], 48, PAPER, True)
        if mode == "pair":
            self.pair(game, tick)
        elif mode == "samples":
            self.samples(game)
        elif mode == "direction":
            self.direction(tick)
        else:
            assert mode == "results"
            self.results()
        self.draw.line((60, 680, 1380, 680), fill=LINE, width=2)
        self.text(60, 718, scene["caption"], 31, PAPER)
        return self.canvas.tobytes()


def render(output, root):
    benchmarks = HERE.parents[1]
    sys.path.insert(0, str(benchmarks / "round-entry/one-key"))
    from evidence import Recordings

    summary = read(HERE / "episodes/summary.json")
    cameras = footage(Recordings(benchmarks), root, summary, read(HERE / "choices.json"))
    scenes = storyboard()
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
    return dict(video=digest(output), summary=digest(HERE / "episodes/summary.json"), fps=FPS, frames=frames,
                scenes=scenes, original_jpegs={game: {r: sorted(keys) for r, keys in tracks.items()}
                                               for game, tracks in renderer.used.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as folder:
        print(json.dumps(render(args.output.resolve(), Path(folder)), indent=2))
