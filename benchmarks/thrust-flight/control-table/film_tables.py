"""Cut the two registered pairs from their original organizer camera packets and receipts."""

from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageDraw, ImageStat

from score_tables import HERE, commands, read
from film import Camera, BG, WHITE, MUTED, BLUE, font

WIDTH, HEIGHT = 1280, 700
PANEL = (572, 429)
Y = 164
X = (32, 676)
FPS = 20


def key_history(folder):
    rows = commands(folder)
    events = []
    for asked, later in zip(rows, rows[1:]):
        if asked["tool"] == "skip":
            continue
        ack = later["previous"]
        if ack["ok"] and ack["tool"] == asked["tool"]:
            events.append(
                (ack["received_frame"], asked["tool"], asked["params"].get("key", ""))
            )
    return events


def make(games, out):
    results = read(HERE / "results.json")["courses"]
    command = [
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
        str(out),
    ]
    sample = []
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for section, (case, title, line) in enumerate(
            (
                (
                    "B",
                    "The game’s own control table",
                    "Space / ArrowUp / W   |   Thrust upward (hold)",
                ),
                ("E", "The columns change places", "Hold to climb   |   ArrowUp / W"),
            )
        ):
            roles = ("released", "trial")
            folders = [games / (case + "-" + r) for r in roles]
            cameras = [Camera(f) for f in folders]
            moves = [key_history(f) for f in folders]
            scores = [results[case][r] for r in roles]
            for index in range(200):
                tick = 1 + round(min(index, 179) * 895 / 179)
                im = Image.new("RGB", (WIDTH, HEIGHT), BG)
                pen = ImageDraw.Draw(im)
                pen.text((32, 15), title, font=font(39, True), fill=WHITE)
                pen.text((32, 73), line, font=font(27), fill=BLUE)
                pen.text(
                    (1248, 78),
                    f"{tick / 20:.1f} / 45 s",
                    anchor="ra",
                    font=font(23),
                    fill=MUTED,
                )
                for i, role in enumerate(roles):
                    x = X[i]
                    pen.text(
                        (x, 120),
                        ("Released notebook", "Table reader")[i],
                        font=font(27, True),
                        fill=WHITE,
                    )
                    im.paste(
                        cameras[i].show(cameras[i].photos[tick], None, PANEL), (x, Y)
                    )
                    gates = sum(
                        p["attempt"] == 1 and p["after"]["frame"] <= tick
                        for p in scores[i]["passages"]
                    )
                    pen.text(
                        (x, 603),
                        f"{gates} first-flight gate" + ("" if gates == 1 else "s"),
                        font=font(27, True),
                        fill=WHITE,
                    )
                    pos = bisect_right([e[0] for e in moves[i]], tick)
                    if pos:
                        f, tool, key = moves[i][pos - 1]
                        label = {
                            "key_down": "Hold",
                            "key_up": "Release",
                            "press_key": "Press",
                        }.get(tool, tool)
                        text = f"Last accepted input   {label} {key} at {f / 20:.2f} s"
                    else:
                        text = "No key accepted yet"
                    pen.text((x, 650), text, font=font(22), fill=MUTED)
                proc.stdin.write(im.tobytes())
                if index in (52, 185):
                    sample.append(
                        dict(
                            frame=section * 200 + index,
                            tick=tick,
                            images=[cam.photos[tick] for cam in cameras],
                        )
                    )
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg did not finish the camera comparison")
    for row in sample:
        blob = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(row["frame"] / FPS),
                "-i",
                str(out),
                "-frames:v",
                "1",
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "-",
            ]
        )
        with Image.open(BytesIO(blob)) as decoded:
            for x, k, role in zip(X, row["images"], ("released", "trial"), strict=True):
                case = "B" if row["frame"] < 200 else "E"
                cam = Camera(games / (case + "-" + role))
                got = decoded.convert("RGB").crop((x, Y, x + PANEL[0], Y + PANEL[1]))
                assert (
                    max(
                        ImageStat.Stat(
                            ImageChops.difference(got, cam.show(k, None, PANEL))
                        ).mean
                    )
                    < 8
                )
    return dict(
        seconds=20,
        frames=400,
        size=[WIDTH, HEIGHT],
        chapters=[{"seconds": 0, "case": "B"}, {"seconds": 10, "case": "E"}],
        samples=sample,
        sha256=sha256(out.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("games", type=Path)
    args = ap.parse_args()
    result = make(args.games, HERE / "flying-from-the-manual.mp4")
    (HERE / "film.json").write_text(json.dumps(result, indent=2) + "\n")
