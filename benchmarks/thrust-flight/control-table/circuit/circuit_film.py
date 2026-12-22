"""Show both ordinary circuits from the organizer's opening pictures and final receipts."""

from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageStat

from run_circuits import HERE, digest
from retain_circuits import GAMES

sys.path.insert(0, str(HERE.parents[1]))
from film import font, BG, WHITE, BLUE, MUTED

NAMES = ("Off Line", "Blarglike", "Cavebots", "Asteroid Capitalist")
XS = (36, 668)
Y = 154
PANEL = (574, 430)
WIDTH, HEIGHT, FPS = 1280, 700, 15
FILE = HERE / "four-games-in-stock-order.mp4"


def panel(path):
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail(PANEL, Image.Resampling.LANCZOS)
        out = Image.new("RGB", PANEL, (6, 13, 20))
        out.paste(im, ((PANEL[0] - im.width) // 2, (PANEL[1] - im.height) // 2))
        return out


def maze_peak(root, slot):
    practice = json.loads((root / slot / "practice.json").read_bytes())
    episode = next(e for e in practice["episodes"] if e["game"] == "blarglike")
    return episode["practice_score"]["picture"]


def verify_film(root, meta):
    assert digest(FILE) == meta["sha256"]
    details = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,nb_frames,duration,r_frame_rate",
                "-of",
                "json",
                str(FILE),
            ]
        )
    )["streams"][0]
    assert (
        details["width"],
        details["height"],
        int(details["nb_frames"]),
        float(details["duration"]),
    ) == (WIDTH, HEIGHT, 300, 20.0)
    assert details["r_frame_rate"] == "15/1"
    assert [s["time"] for s in meta["samples"]] == [2, 5, 7, 10, 14]
    for sample in meta["samples"]:
        seconds = sample["time"]
        if seconds == 7:
            expected = []
            for slot in ("clocked-release", "clocked-trial"):
                score = maze_peak(root, slot)
                path = Path(slot, "blarglike", score["image"])
                expected.append({"path": str(path), "sha256": score["sha256"]})
        else:
            game = GAMES[int(seconds // 4)]
            target = (int(seconds % 4 * FPS) + 1) * 4
            expected = []
            for slot in ("ordinary-release", "ordinary-trial"):
                opening = root / slot / game / "opening"
                eligible = [p for p in opening.glob("*.jpg") if int(p.stem) <= target]
                last = max(eligible, key=lambda p: int(p.stem)) if eligible else None
                expected.append(
                    {"path": str(last.relative_to(root)), "sha256": digest(last)}
                    if last
                    else None
                )
        assert sample["pictures"] == expected
    for s in meta["samples"]:
        data = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(s["time"]),
                "-i",
                str(FILE),
                "-frames:v",
                "1",
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "-",
            ]
        )
        with Image.open(BytesIO(data)) as screen:
            for x, picture in zip(XS, s["pictures"], strict=True):
                if picture is None:
                    continue
                original = root / picture["path"]
                assert digest(original) == picture["sha256"]
                decoded = screen.convert("RGB").crop((x, Y, x + PANEL[0], Y + PANEL[1]))
                assert (
                    max(
                        ImageStat.Stat(
                            ImageChops.difference(decoded, panel(original))
                        ).mean
                    )
                    < 8
                )


def timed_maze_card(root, runs):
    card = Image.new("RGB", (WIDTH, HEIGHT), BG)
    pen = ImageDraw.Draw(card)
    pen.text((36, 15), "Blarglike", font=font(41, True), fill=WHITE)
    pen.text(
        (36, 73),
        "Timed runs   ·   Highest pictured score in each 30-second game",
        font=font(25),
        fill=BLUE,
    )
    pictures = []
    for x, slot, label in zip(
        XS,
        ("clocked-release", "clocked-trial"),
        ("Released notebook", "Table reader"),
        strict=True,
    ):
        photo = maze_peak(root, slot)
        result = runs[slot]["games"]["blarglike"]
        assert (
            photo["score"] == result["pictured_value"]
            and photo["score"] == photo["floor"] * photo["nutrients"]
        )
        path = root / slot / "blarglike" / photo["image"]
        assert digest(path) == photo["sha256"]
        pen.text((x, 113), label, font=font(25, True), fill=WHITE)
        card.paste(panel(path), (x, Y))
        pen.text(
            (x, 602),
            f"Camera at {photo['seconds']:.1f} s   ·   Floor {photo['floor']}",
            font=font(23),
            fill=MUTED,
        )
        pen.text(
            (x, 644),
            f"{photo['score']} points   ·   {result['timing']['observed']} / 149 replies",
            font=font(25, True),
            fill=WHITE,
        )
        pictures.append(
            {"path": str(path.relative_to(root)), "sha256": photo["sha256"]}
        )
    return card.tobytes(), pictures


def render(root, results):
    samples = []
    runs = results["runs"]
    roles = ("ordinary-release", "ordinary-trial")
    maze_still, maze_pictures = timed_maze_card(root, runs)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x700",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(FILE),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for g, (game, title) in enumerate(zip(GAMES, NAMES, strict=True)):
            folders = [root / r / game / "opening" for r in roles]
            lists = [sorted(int(f.stem) for f in p.glob("*.jpg")) for p in folders]
            for i in range(60):
                if game == "blarglike" and i >= 30:
                    if i == 45:
                        samples.append(
                            {"time": (g * 60 + i) / FPS, "pictures": maze_pictures}
                        )
                    enc.stdin.write(maze_still)
                    continue
                target = (i + 1) * 4
                card = Image.new("RGB", (WIDTH, HEIGHT), BG)
                pen = ImageDraw.Draw(card)
                pen.text((36, 15), title, font=font(41, True), fill=WHITE)
                pen.text(
                    (36, 73),
                    f"Game {g + 1} of 4   ·   Ordinary practice at 3× speed",
                    font=font(25),
                    fill=BLUE,
                )
                pictures = []
                for x, folder, frames, role, label in zip(
                    XS,
                    folders,
                    lists,
                    roles,
                    ("Released notebook", "Table reader"),
                    strict=True,
                ):
                    pen.text((x, 113), label, font=font(25, True), fill=WHITE)
                    pos = bisect_right(frames, target)
                    if pos:
                        f = frames[pos - 1]
                        path = folder / f"{f:05d}.jpg"
                        card.paste(panel(path), (x, Y))
                        pictures.append(
                            {
                                "path": str(path.relative_to(root)),
                                "sha256": digest(path),
                            }
                        )
                        caption = f"Camera at {f / 20:.1f} s"
                    else:
                        pictures.append(None)
                        caption = "Waiting for the first camera picture"
                    result = runs[role]["games"][game]
                    pen.text((x, 602), caption, font=font(23), fill=MUTED)
                    pen.text(
                        (x, 644),
                        f"Whole game   {result['timing']['observed']} / 149 replies",
                        font=font(25, True),
                        fill=WHITE,
                    )
                if i == (15 if game == "blarglike" else 30):
                    samples.append({"time": (g * 60 + i) / FPS, "pictures": pictures})
                enc.stdin.write(card.tobytes())
        card = Image.new("RGB", (WIDTH, HEIGHT), BG)
        p = ImageDraw.Draw(card)
        p.text(
            (42, 20), "The fourth game at 19.2 seconds", font=font(41, True), fill=WHITE
        )
        p.text(
            (42, 89),
            "In the first trial, a 186 ms reply preceded a missed turn.",
            font=font(25),
            fill=MUTED,
        )
        for x, v in (
            (42, "Run"),
            (430, "Reply time"),
            (735, "Next turn"),
            (1005, "All four games"),
        ):
            p.text((x, 165), v, font=font(22, True), fill=BLUE)
        names = (
            "Release · timed",
            "Trial · timed",
            "Trial · ordinary",
            "Release · ordinary",
        )
        for i, (slot, label) in enumerate(
            zip(
                (
                    "clocked-release",
                    "clocked-trial",
                    "ordinary-trial",
                    "ordinary-release",
                ),
                names,
                strict=True,
            )
        ):
            r = runs[slot]
            t = r["games"][GAMES[-1]]["timing"]
            hit = t["frame384"]
            y = 226 + 76 * i
            vals = (
                label,
                f"{hit['relay_ms']:.1f} ms" if hit else "Missing",
                "Received" if t["received388"] else "Missing",
                f"{r['delivered']} / 596",
            )
            for x, val in zip((42, 430, 735, 1005), vals, strict=True):
                p.text((x, y), val, font=font(27), fill=WHITE)
        p.text(
            (42, 600),
            "Each row is one fresh process playing the same four games in order.",
            font=font(24),
            fill=MUTED,
        )
        for _ in range(60):
            enc.stdin.write(card.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Could not finish the circuit replay")
    return dict(
        seconds=20,
        frames=300,
        size=[WIDTH, HEIGHT],
        chapters=[
            dict(seconds=t, name=n)
            for t, n in (
                (0, NAMES[0]),
                (4, NAMES[1]),
                (6, "The timed maze scores"),
                (8, NAMES[2]),
                (12, NAMES[3]),
                (16, "The fourth-game clock"),
            )
        ],
        samples=samples,
        sha256=sha256(FILE.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    meta = render(args.root, json.loads((HERE / "results.json").read_bytes()))
    verify_film(args.root, meta)
    (HERE / "film.json").write_text(json.dumps(meta, indent=2) + "\n")
