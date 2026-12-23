"""Show both cars at the measured turns and the finishes of all six native pairs."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera, FPS, GREEN, MUTED, PAPER, text


def read(path):
    return json.loads(path.read_bytes())


def render(root, output):
    results = read(HERE / "results.json")
    cases = results["conclusions"]
    assert all(row["eligible"] for row in cases.values())
    repeats = (
        set(read(HERE / "repeats.json")) if (HERE / "repeats.json").exists() else set()
    )

    def camera(case, role):
        group = "repeat" if case in repeats else "first"
        return Camera(root / group / case / (case + "-" + role))

    def score(case, role):
        return cases[case]["roles"][role]

    def label(case, role):
        row = score(case, role)
        crashes = row["crashes"]
        return f"{row['best']} points   /   {crashes} crash" + (
            "" if crashes == 1 else "es"
        )

    # For the crash scene, show the shortest intervention with the longest first life.
    labels = {"first": "87.00 s only", "second": "87.20 s only", "both": "Both replies"}
    longest = max(
        labels, key=lambda name: score("order4-" + name, "trial")["first_end"]
    )
    later = "order4-" + longest
    cameras = {
        case: camera(case, role)
        for case, role in (
            ("open6-control", "release"),
            ("open6-first", "release"),
            ("order4-control", "trial"),
            (later, "trial"),
        )
    }
    controls = [camera("order4-control", role) for role in ("release", "trial")]
    choices = read(HERE / "choices.json")
    for role, cam in zip(("release", "trial"), controls):
        for f in (1740, 1744):
            assert cam.frames[f] == choices["order4"][str(f)][role]["picture"]

    def pair(img, draw, cams, headers, footers, tick):
        for x, cam, header, footer in zip((100, 706), cams, headers, footers):
            text(draw, x, 154, header, 30, GREEN, True)
            img.paste(cam.at(tick, 405), (x, 207))
            text(draw, x, 637, footer, 29, bold=True)
        text(draw, 48, 690, f"Race clock   {tick / FPS:.2f} s", 18, MUTED)

    def keys(applied):
        return "   ".join(
            "+".join(k.removeprefix("Arrow").lower() for k in tick) or "wait"
            for tick in applied
        )

    after_first = [camera(case, "trial") for case in ("order4-control", "order4-first")]
    record = results["records"]["trial"]
    same_camera = record["next_reply"]["order4"]
    assert all(cam.frames[1744] == same_camera["picture"] for cam in after_first)
    assert all(
        same_camera[direction]["matches_other_native"]
        for direction in ("original", "exchanged")
    )
    replies = []
    for case in ("order4-control", "order4-first"):
        group = "repeat" if case in repeats else "first"
        replies.append(
            keys(record["cases"][group + "/" + case]["programs"]["1744"]["applied"])
        )

    early = ("open6-control", "open6-first")
    late = ("order4-control", later)
    crash = score(late[0], "trial")["first_end"]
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
        "1280x720",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for frame in range(30 * FPS):
            image = Image.new("RGB", (1280, 720), PAPER)
            draw = ImageDraw.Draw(image)
            if frame < 7 * FPS:
                tick = 78 + frame // 2
                text(
                    draw,
                    47,
                    27,
                    "One turn on the road that cost 21 lives",
                    47,
                    bold=True,
                )
                text(
                    draw,
                    49,
                    99,
                    "Same driver on both sides. The right car borrows one steering reply at 4.80 seconds.",
                    26,
                    MUTED,
                )
                pair(
                    image,
                    draw,
                    [cameras[c] for c in early],
                    ("Stripe driver", "One borrowed turn"),
                    [label(c, "release") for c in early],
                    tick,
                )
            elif frame < 10 * FPS:
                text(draw, 47, 27, "Two drivers see the same road", 47, bold=True)
                text(
                    draw,
                    49,
                    99,
                    "At 87.00 s the score digits differ. Everything below them matches.",
                    26,
                    MUTED,
                )
                pair(
                    image,
                    draw,
                    controls,
                    ("Stripe driver's next four keys", "Wider driver's next four keys"),
                    [
                        keys(choices["order4"]["1740"][r]["applied"])
                        for r in ("release", "trial")
                    ],
                    1740,
                )
            elif frame < 14 * FPS:
                text(draw, 47, 27, "Same camera. Different next turn.", 47, bold=True)
                text(
                    draw,
                    49,
                    99,
                    "The wider driver sees the exact same picture in both runs. Its previous steering is still queued.",
                    26,
                    MUTED,
                )
                pair(
                    image,
                    draw,
                    after_first,
                    ("After its own turn", "After borrowing the stripe turn"),
                    replies,
                    1744,
                )
            elif frame < 22 * FPS:
                tick = crash - 4 * FPS + frame - 14 * FPS
                text(draw, 47, 27, "What happened at the crash?", 47, bold=True)
                text(
                    draw,
                    49,
                    98,
                    "The wider driver plays both sides. The right car borrows the stripe driver's steering.",
                    26,
                    MUTED,
                )
                header = labels[longest] if longest != "both" else "87.00 and 87.20 s"
                pair(
                    image,
                    draw,
                    [cameras[c] for c in late],
                    ("Ordinary steering", header),
                    [label(c, "trial") for c in late],
                    tick,
                )
            else:
                text(draw, 46, 27, "Which turn changed the finish?", 47, bold=True)
                text(
                    draw,
                    48,
                    103,
                    "Best points in one life and crashes across two minutes. Both drivers ran every test.",
                    27,
                    MUTED,
                )
                for x, title in zip(
                    (52, 557, 911),
                    ("Steering exchanged", "Stripe driver", "Wider driver"),
                ):
                    text(draw, x, 184, title, 27, GREEN, True)
                rows = (
                    ("open6-control", "First road, ordinary"),
                    ("open6-first", "At 4.80 s"),
                    ("order4-control", "Second road, ordinary"),
                    ("order4-first", "At 87.00 s"),
                    ("order4-second", "At 87.20 s"),
                    ("order4-both", "At both times"),
                )
                for i, (case, desc) in enumerate(rows):
                    y = 247 + 60 * i + (20 if i >= 2 else 0)
                    text(draw, 52, y, desc, 31, bold=case.endswith("control"))
                    for x, role in zip((557, 911), ("release", "trial")):
                        row = score(case, role)
                        text(
                            draw,
                            x,
                            y,
                            f"{row['best']}   /   {row['crashes']}",
                            32,
                            bold=True,
                        )
                text(
                    draw,
                    50,
                    675,
                    "Original Linux practice cameras at 20 frames per second. Scores read from the game.",
                    22,
                    MUTED,
                )
            proc.stdin.write(image.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("captures", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.captures.resolve(), args.output)
