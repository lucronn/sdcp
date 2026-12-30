"""Make the side-by-side MORTAR replay from the archived ordinary cameras."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw


HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "release-aim"
STYLE = run_path(str(HERE.parent / "still-questions/film.py"))
PAPER, MUTED, BG, BEFORE, AFTER, LINE = (STYLE[k] for k in ("PAPER", "MUTED", "BG", "BEFORE", "AFTER", "LINE"))
FPS, SIZE = STYLE["FPS"], STYLE["SIZE"]
digest, read, pinned = STYLE["digest"], STYLE["read"], STYLE["pinned"]
ROLES = ("candidate", "r46")
INK = "#006955"


def ordinary(folder):
    summary = folder / "episodes/summary.json"
    panel = read(summary)
    row, = [r for r in panel["ordinary"] if r["game"] == "mortar"]
    source = summary.parent / "mortar/0"
    result = pinned(source / "capture.json", row["capture"])
    assert result["game"] == "mortar" and result["delay_ms"] == row["delay_ms"] == 0
    archive = source / "pictures.tar.xz"
    assert digest(archive) == row["archive"] == result["archive"]["sha256"]
    for role, card in result["players"].items():
        assert card["notebook"] == panel["players"][role]
    pins = dict(summary=digest(summary), capture=row["capture"], archive=row["archive"])
    return result, archive, pins


def footage(reader, root):
    old, first, before = ordinary(PRIOR)
    new, second, after = ordinary(HERE)
    assert new["prior_capture"] == before["capture"] and new["prior_archive"] == old["archive"]
    assert old["seed"] == new["seed"] and old["players"]["candidate"] == new["players"]["r45"]
    folder = root / "mortar"
    assert reader.restore(first, ["parent", "candidate"], folder) == old["archive"]["pictures"]
    assert reader.restore(second, ["r46"], folder) == new["archive"]["pictures"]
    tracks = {role: STYLE["camera"](folder / role, data["players"][role])
              for role, data in zip(ROLES, (old, new), strict=True)}
    left, right = (tracks[r] for r in ROLES)
    assert left["views"][:164] == right["views"][:164]
    assert all(left["replies"][f] == right["replies"][f] for f in range(4, 160, 4))
    press = ["press_key", {"key": "Space", "hold_ms": 1000}]
    for track, request in ((left, 160), (right, 164)):
        assert track["replies"][132] == track["replies"][request] == press
        assert all(f in track["down"] for f in range(136, 156))
        assert track["down"].intersection(range(156, 188)) == set(range(request + 4, request + 24))
    assert right["replies"][160] == ["skip", {}] and 188 not in right["down"]
    return {"mortar": tracks}, dict(r45=before, r46=after)


def measure(folder, cameras):
    """Locate the only saturated pink object on the player's half-size JPEG grid."""
    def bounds(role, tick):
        key = cameras["mortar"][role]["views"][tick - 1]
        with Image.open(folder / role / "pictures" / (key + ".jpg")) as image:
            image.draft("RGB", (320, 200))
            assert image.size == (320, 200)
            red, green, _ = image.convert("RGB").split()
            return ImageChops.subtract(red, green).point(lambda p: 255 if p > 74 else 0).getbbox()

    previous, current = ROLES
    boxes = [bounds(current, f) for f in range(157, 161)]
    centers = [(top + bottom) / 2 for _, top, _, bottom in boxes]
    assert centers == [178, 172, 166.5, 161]
    speed = (centers[0] - centers[-1]) / 3
    # One 4-frame delivery interval followed by a 20-frame hold.
    predicted = boxes[-1][1] - speed * 24
    assert predicted == 19
    for role in ROLES:
        assert bounds(role, 156) is None
        assert bounds(role, 184) == (232, 16, 250, 28)
        assert bounds(role, 185) == (232, 10, 250, 22)
        assert bounds(role, 188) is None
    for tick in range(189, 193):
        assert bounds(previous, tick) is None and bounds(current, tick)[1] > 150
    return dict(centers=centers, predicted_top=predicted, actual_top=bounds(current, 184)[1])


def storyboard():
    scenes = []

    def scene(first, last, copies, title, caption, mode="pair"):
        scenes.append(dict(first=first, last=last, copies=copies, title=title, caption=caption, mode=mode))

    def pause(frame, seconds, title, caption, mode="pair"):
        scene(frame, frame, round(seconds * FPS), title, caption, mode)

    title = "When should SDCP fire again?"
    caption = "Hold Space to charge. Let go to fire. Watch the pink shot."
    pause(156, 3.5, title, caption)
    scene(157, 160, 8, title, caption)
    pause(160, 4.5, "Four frames tell SDCP how fast the shot is moving",
          "In SDCP’s view, the shot rises 17 pixels in 0.15 seconds.", "frames")
    pause(160, 5, "What if both players charge now?",
          "At this speed, the first shot would still be on screen at the next release.", "forecast")
    title = "SDCP 46 waits one turn"
    caption = "It asks for the same one-second hold, just 0.2 seconds later."
    scene(161, 164, 6, title, caption)
    pause(164, 2.5, title, caption)
    scene(165, 184, 4, "Watch the Space keys",
          "Each key goes down 0.2 seconds after the player asks to charge.")
    pause(184, 3, "The left player releases first",
          "The pink shot is still visible near the top, just where SDCP 46 expected it.")
    pause(185, 3, "No new shot on the left",
          "Look above the launcher. The first shot is still in the air.")
    scene(186, 188, 7, "Watch the top edge", "The first shot is about to leave both screens.")
    pause(188, 2.5, "The first shot clears",
          "At 9.40 s, SDCP 46 releases Space. Watch the launcher on the right.")
    title = "A new shot on the right"
    caption = "Both held Space for one second. Waiting 0.2 seconds gave the first shot time to clear."
    scene(189, 192, 8, title, caption)
    pause(192, 3.5, title, caption)
    return scenes


class Renderer(STYLE["Renderer"]):
    def strip(self):
        for i, center in enumerate(self.summary["centers"]):
            tick = 157 + i
            x = 60 + i * 335
            self.text(x + 157, 166, f"{tick / FPS:.2f} s", 30, AFTER, True, anchor="mt")
            image = self.frame("mortar", "r46", tick).crop((420, 272, 546, 398))
            self.canvas.paste(image.resize((315, 315), Image.Resampling.NEAREST), (x, 222))
            # The dashed reference stays at the first observed center in all four crops.
            start = 222 + (178 - 136) * 5
            y = 222 + round((center - 136) * 5)
            for k in range(12, 303, 14):
                if k < 99 or k > 207:
                    self.draw.line((x + k, start, x + k + 6, start), fill="#627384", width=3)
            self.draw.polygon([(x + 85, y - 9), (x + 102, y), (x + 85, y + 9)], fill=INK)
            self.draw.rectangle((x, 537, x + 314, 542), AFTER)
            rise = 178 - center
            label = f"Up {rise:g} pixels" if i else "First position"
            self.text(x + 157, 575, label, 30, PAPER, True, anchor="mt")

    def callout(self, x, y, target, label, color):
        self.draw.line((x + 260, y, x + target - 8, y), fill=BG, width=3)
        self.draw.polygon([(x + target - 18, y - 7), (x + target - 4, y),
                           (x + target - 18, y + 7)], fill=BG)
        self.draw.rounded_rectangle((x + 21, y - 23, x + 298, y + 23), 9, BG)
        self.text(x + 159, y - 11, label, 23, color, True, 259, "mt")

    def pair(self, tick, forecast):
        for i, role in enumerate(ROLES):
            x = 60 + 680 * i
            color = AFTER if i else BEFORE
            held = tick in self.cameras["mortar"][role]["down"]
            request = 160 + i * 4
            down, up = request + 4, request + 24
            if tick < 160:
                status = "Released"
            elif tick < request:
                status = "Waits 0.2 s"
            elif tick < down:
                status = "Requests a hold"
            elif tick < up:
                status = "Charging"
            elif held:
                status = "Charging again"
            else:
                status = "Released"
            self.text(x, 153, f"SDCP {45 + i}", 31, color, True)
            self.text(x + 310, 156, status, 25, PAPER, True, 250, "mt")
            self.draw.rounded_rectangle((x + 458, 142, x + 639, 187), 9, color if held else LINE)
            self.text(x + 549, 153, "Space down" if held else "Space up", 24, BG if held else PAPER, True, 169, "mt")
            self.canvas.paste(self.frame("mortar", role, tick), (x, 204))
            if forecast and i:
                y = 204 + 2 * self.summary["predicted_top"] + 12
                for p in range(int(y) + 32, 508, 15):
                    self.draw.ellipse((x + 479, p, x + 485, p + 6), fill=INK)
                self.draw.rectangle((x + 459, y - 16, x + 505, y + 16), outline=INK, width=4)
                self.callout(x, y, 459, "Expected at 9.20 s", color)
                self.callout(x, 526, 462, "Shot now", color)
            if not i and tick in (184, 185):
                self.callout(x, 248 if tick == 184 else 236, 463, "Still in flight", color)
                if tick == 185:
                    self.callout(x, 558, 448, "No new shot", color)
            if i and tick >= 189:
                self.callout(x, 204 + 2 * self.summary["centers"][tick - 189], 438, "New shot", color)
            self.draw.rectangle((x, 604, x + 639, 611), LINE)
            progress = min(1, max(0, (tick - down) / 20))
            if progress:
                self.draw.rectangle((x, 604, x + round(639 * progress), 611), color)
            if tick < request:
                label = "Last hold   6.80 – 7.80 s" if tick < 160 else "Next decision at 8.20 s"
            else:
                name = "Last hold" if tick >= up else "Hold"
                label = f"{name}   {down / FPS:.2f} – {up / FPS:.2f} s"
            self.text(x, 632, label, 24, MUTED)
            self.text(x + 640, 632, f"Game time   {tick / FPS:.2f} s", 25, color, True, anchor="rt")

    def render(self, scene, tick):
        self.canvas = Image.new("RGB", SIZE, BG)
        self.draw = ImageDraw.Draw(self.canvas)
        self.text(60, 26, "SDCP    /    LOCAL PRACTICE", 24, AFTER, True)
        self.text(720, 26, "MORTAR    /    AUTONOMOUS PLAY", 23, MUTED, True, anchor="mt")
        speed = "PAUSED" if scene["first"] == scene["last"] else f"{scene['copies']}× SLOWER"
        self.text(1380, 26, speed, 23, MUTED, True, anchor="rt")
        self.text(60, 69, scene["title"], 48, PAPER, True)
        if scene["mode"] == "frames":
            self.strip()
        else:
            self.pair(tick, scene["mode"] == "forecast")
        self.draw.line((60, 680, 1380, 680), fill=LINE, width=2)
        self.text(60, 718, scene["caption"], 31, PAPER)
        return self.canvas.tobytes()


def render(output, root):
    benchmarks = HERE.parents[1]
    sys.path.insert(0, str(benchmarks / "round-entry/one-key"))
    from evidence import Recordings

    cameras, sources = footage(Recordings(benchmarks), root)
    measurements = measure(root / "mortar", cameras)
    renderer = Renderer(benchmarks.parent / "site/fonts", root, cameras, measurements)
    renderer.used["mortar"] = {r: set() for r in ROLES}
    scenes = storyboard()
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
    return dict(video=digest(output), summary=sources["r46"]["summary"], sources=sources,
                measurements=measurements, fps=FPS, frames=frames, scenes=scenes,
                original_jpegs={"mortar": {name: sorted(renderer.used["mortar"][role])
                                           for name, role in zip(("r45", "r46"), ROLES, strict=True)}})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as folder:
        print(json.dumps(render(args.output.resolve(), Path(folder)), indent=2, allow_nan=False))
