"""Rebuild the DIVARR comparison from the two registered one-minute cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from os import link
from pathlib import Path
from runpy import run_path
from subprocess import PIPE, Popen
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


GAME = "divarr"
REPORTS = {
    "parent": "5e2198da7db7839a4d9c84997eb2f491e742d7cda5aa39236ca5b9f8f4ffc2f0",
    "candidate": "df124285371948afbe5eb68550ae82d31b5ca92d229fd21e47bd68498ab5a053",
}
FPS = 20
SIDE = 1200
BOARD = (120, 0, 520, 400)
INK, PAPER, DIM = "#0c1826", "#f5f7fa", "#bbcddd"
ORANGE, MINT, LINE = "#ffbe71", "#55dfbd", "#2b4158"
TEAL = "#00755e"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def deliveries(folder, track, controls):
    """A reply requests a tap. The following receipt and key program establish when it landed."""
    taps = []
    previous = None
    packets = (folder / "camera-requests.jsonl").read_bytes().splitlines()
    for packet in map(json.loads, packets):
        tick = packet["frame"]
        fields = packet["fields"]
        assert fields["info"]["controls"] == controls
        reply = track["replies"][tick]
        if previous:
            receipt = fields["last_action"]
            assert receipt["tool"] == previous[0] and receipt["frame"] == tick and receipt["ok"] is True
            if previous[0] == "press_key":
                assert previous[1]["key"] == "Space" and previous[1].get("hold_ms", 100) == 100
                press, = [part for part in fields["program"] if part["keys"]]
                assert press["start_frame"] == tick and press["end_frame"] == tick + 2
                taps.append(dict(request=tick - 4, down=tick, up=tick + 2))
        assert reply[0] in ("press_key", "skip")
        previous = reply
    assert track["down"] == {f for tap in taps for f in range(tap["down"], tap["up"])}
    return taps


def footage(style, reader, episodes, root):
    pinned = style["pinned"]
    reports = {role: pinned(episodes / GAME / (role + ".json"), pin) for role, pin in REPORTS.items()}
    registration = reports["parent"]["registration"]
    plan = pinned(episodes.parent / "registration.json", registration)
    lock = pinned(episodes.parent / "freeze.json", plan["freeze"])
    case = plan["games"][GAME]
    assert case == lock["familiar_cases"][GAME] and case["seconds"] == 60
    assert lock["minimum_consecutive_score_frames"] == 2
    controls = case["registry"]["controls"]
    assert "Press Space to begin," in controls and controls.splitlines()[1:] == ["Tap Space to fire / split."]
    cameras, sources = {}, {}
    for role, report in reports.items():
        card, replay = report["recorded"], report["replay"]
        assert report["game"] == GAME and report["role"] == role and report["seed"] == case["seed"]
        assert report["registration"] == registration and report["seconds"] == case["seconds"]
        assert report["notebook"] == card["notebook"] == replay["notebook"] == lock["players"][role]["notebook"]
        assert card["steps"] == replay["matching"] == 299 and card["receipts"] == 298
        assert replay["ordered_requests"] == card["ordered_requests"] and card["relay_ms"]["maximum"] < 200
        archive = episodes / GAME / (role + ".tar.xz")
        assert digest(archive) == report["archive"]["sha256"]
        assert reader.restore(archive, [role], root / GAME) == report["archive"]["pictures"]
        folder = root / GAME / role
        track = style["camera"](folder, card)
        taps = deliveries(folder, track, controls)
        score = card["scores"]["60"]
        assert len(taps) == card["calls"].get("press_key", 0)
        cameras[role] = dict(track, taps=taps, score=score)
        sources[role] = dict(notebook=card["notebook"], report=REPORTS[role], archive=report["archive"]["sha256"],
                             ordered_requests=card["ordered_requests"], matching=replay["matching"], calls=card["calls"],
                             receipts=card["receipts"], taps=taps, score=score)
    left, right = cameras["parent"], cameras["candidate"]
    assert len(set(left["views"])) == 1 and left["views"][:9] == right["views"][:9]
    assert left["views"][9] != right["views"][9]
    assert all(move == ["skip", {}] for move in left["replies"].values()) and left["score"]["points"] == 0
    assert [tap["down"] for tap in right["taps"][:3]] == [8, 28, 48]
    return cameras, dict(registration=registration, freeze=plan["freeze"], controls=controls,
                         seed=case["seed"], first_different_picture=10, players=sources)


def storyboard(track):
    scenes = []

    def clip(start, end, copies, title, caption, view="pair"):
        scenes.append(dict(first=start, last=end, copies=copies, title=title, caption=caption, view=view))

    def pause(tick, seconds, *args):
        clip(tick, tick, round(FPS * seconds), *args)

    first = next(record for record in track["score"]["records"] if record["points"])
    hit = first["frame"]
    clip(hit - 17, hit + 14, 2, "The left bot is running.", "I checked.")
    pause(4, 5, "Both got the same instruction.", "46 needed [Tap]. 47 reads the sentence.", "words")
    pause(4, 3.5, "“Press Space to begin…”", "46 skips. 47 asks for a 100 ms tap.")
    clip(5, 8, 6, "The first tap", "The game applies the tap 0.2 seconds later.")
    pause(8, 1.8, "The first tap", "The game applies the tap 0.2 seconds later.")
    clip(9, 23, 3, "The round starts.", "Watch the launcher on the right.")
    clip(24, 44, 4, "Tap again to fire.", "One shot heads straight up.")
    pause(44, 1.5, "Tap again to fire.", "One shot heads straight up.", "single")
    clip(45, 64, 4, "One more tap splits it.", "Watch the two shots move apart.")
    pause(64, 1.8, "One more tap splits it.", "Watch the two shots move apart.", "split")
    clip(hit - 21, hit + 10, 2, "Keep tapping.", "The score is in the top left of each game.")
    pause(hit + 10, 2.5, f"First hit. {first['points']} points.", "46 skipped all 299 turns.", "score")
    pause(track["score"]["frame"], 5, "Best score in one minute", "I counted scores visible for two frames.", "result")
    return scenes


def words(view, sentence):
    """Show the title's shorthand next to the corresponding line from the actual brief."""
    image = view.frame(GAME, "candidate", 4)
    view.text(52, 265, "ON THE TITLE SCREEN", 30, DIM, True)
    view.canvas.paste(image.crop((149, 194, 491, 280)).resize((1096, 276), Image.Resampling.NEAREST), (52, 323))
    view.text(52, 670, "IN THE WRITTEN CONTROLS", 30, DIM, True)
    pieces = ("Tap", "Space", "to", "fire / split.")
    assert " ".join(pieces) == sentence
    face = view.face(74, True)
    widths = [round(face.getlength(part)) for part in pieces]
    x = (SIDE - sum(widths) - 3 * 31) // 2
    for part, width, note in zip(pieces, widths, ("Gesture", "Key", None, "Action"), strict=True):
        center = x + width // 2
        view.text(center, 824, part, 74, PAPER if note else DIM, True, width + 2, "ms")
        if note:
            view.draw.line((x, 859, x + width, 859), MINT, 5)
            view.text(center, 893, note, 36, MINT, True, anchor="mt")
        x += width + 31


def pair(view, tick, mode):
    for i, (role, color) in enumerate(zip(REPORTS, (ORANGE, MINT), strict=True)):
        x = 48 + i * 568
        track = view.cameras[GAME][role]
        view.text(x, 247, f"SDCP {46 + i}", 43, color, True)
        count = sum(tap["down"] <= tick for tap in track["taps"])
        label = f"{count} tap" if count == 1 else f"{count} taps"
        if mode == "result":
            label = f"{len(track['taps'])} taps total"
        view.text(x + 536, 254, label, 35, PAPER, True, 290, "rt")
        frame = view.frame(GAME, role, tick).crop(BOARD).resize((536, 536), Image.Resampling.NEAREST)
        y = 314
        view.canvas.paste(frame, (x, y))
        if mode in ("single", "split") and i:
            for cx, cy in ([(200, 267)] if mode == "single" else [(139, 253), (258, 253)]):
                px, py = x + round(cx * 1.34), y + round(cy * 1.34)
                view.draw.ellipse((px - 38, py - 38, px + 38, py + 38), outline=TEAL, width=5)
        if mode == "score" and i:
            view.draw.rounded_rectangle((x + 7, y + 6, x + 91, y + 55), 7, outline=TEAL, width=5)
        view.draw.rectangle((x, 850, x + 535, 856), color)
        if mode == "result":
            points = track["score"]["points"]
            view.text(x + 268, 901, f"{points:,} points", 74, color, True, 530, "mt")
            continue
        down = tick in track["down"]
        fill = color if down else LINE
        view.draw.rounded_rectangle((x, 899, x + 252, 978), 14, fill=fill)
        view.text(x + 126, 922, "Space down" if down else "Space up", 35, INK if down else PAPER,
                  True, 236, "mt")
        reply = track["replies"][tick - tick % 4][0]
        status = "Tap queued" if reply == "press_key" else "Skip"
        view.text(x + 535, 921, "100 ms" if down else status, 37, color, True, anchor="rt")


def paint(view, scene, tick, instruction):
    view.canvas = Image.new("RGB", (SIDE, SIDE), INK)
    view.draw = ImageDraw.Draw(view.canvas)
    view.text(48, 44, "SDCP    /    DIVARR", 32, MINT, True)
    mode = scene["view"]
    speed = "PAUSED" if scene["first"] == scene["last"] else f"{scene['copies']}× SLOWER"
    view.text(1152, 44, "LOCAL PRACTICE" if mode in ("words", "result") else speed, 32, DIM, True, anchor="rt")
    view.text(48, 120, scene["title"], 69, PAPER, True, 1104)
    if mode == "words":
        words(view, instruction)
    else:
        view.text(600, 43, f"{tick / FPS:.2f} s", 34, PAPER, True, anchor="mt")
        pair(view, tick, mode)
    view.draw.line((48, 1030, 1152, 1030), LINE, 3)
    view.text(600, 1086, scene["caption"], 46, PAPER, True, 1104, "mt")
    return view.canvas


def render(benchmarks, episodes, output, root):
    rounds = benchmarks / "round-entry"
    style = run_path(str(rounds / "still-questions/film.py"))
    reader = run_path(str(rounds / "one-key/evidence.py"))["Recordings"](benchmarks)
    cameras, sources = footage(style, reader, episodes, root)
    scenes = storyboard(cameras["candidate"])
    view = style["Renderer"](benchmarks.parent / "site/fonts", root, {GAME: cameras}, sources)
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
                    pixels = paint(view, scene, tick, sources["controls"].splitlines()[-1]).tobytes()
                    for _ in range(scene["copies"]):
                        encoder.stdin.write(pixels)
                        frames += 1
        assert encoder.wait() == 0
    link(encoded, output)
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
