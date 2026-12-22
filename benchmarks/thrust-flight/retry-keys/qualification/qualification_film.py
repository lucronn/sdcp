"""Show the previous release and the nominated notebook side by side on their own October camera feeds."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from film import Camera, font


def make(games, movie):
    results = json.loads((HERE / "results.json").read_bytes())["courses"]
    state = json.loads((HERE / "selection.json").read_bytes())
    b = results["B"]
    roles = ("released", "trial")
    cams = [Camera(games / ("B-" + role)) for role in roles]
    tracks = [
        [(e["after"]["frame"], e["attempt"]) for e in b[role]["passages"]]
        for role in roles
    ]
    lost = b["released"]["endings"][0]["frame"]
    session = b["sessions"][0]
    gate = next(e for e in b["trial"]["passages"] if e["attempt"] == 2)
    steps = []
    labels = {}

    def add(t, title, sub, n=1):
        steps.append((t, title, sub, n))

    def cue(name):
        labels[name] = sum(v[3] for v in steps) / 20

    end = 896
    add(
        lost,
        "Both pilots hit the sixth gate",
        "October practice    /    Both pilots cleared five gates in their first flight.",
        44,
    )
    for t in range(lost, end + 1):
        if t == session["reset"]["frame"]:
            cue("restart")
            add(
                t,
                "One score returns to zero",
                f"Game clock {t / 20:.2f} s    /    The previous release is still on Game Over.",
                45,
            )
        if t == gate["inside"]["frame"]:
            cue("gate")
            add(
                t,
                "A gate on the second flight",
                f"Game clock {t / 20:.2f} s    /    The new flight is between the two rims.",
                42,
            )
        add(
            t,
            "After Game Over",
            f"October practice    /    Original speed    /    Game clock {t / 20:.2f} s",
        )
    cue("finish")
    if state["promoted"]:
        title = "The retry is in the contest notebook"
    else:
        title = "The October retry earned another gate"
    add(
        end,
        title,
        "Each pilot’s best flight cleared five gates. The retry brought its total to six.",
        64,
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x760",
        "-r",
        "20",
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
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        movie,
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:
        for t, title, subtitle, n in steps:
            image = Image.new("RGB", (1280, 760), "#12242c")
            draw = ImageDraw.Draw(image)
            draw.text((40, 19), title, font=font(40, True), fill="#fff2d5")
            draw.text((41, 76), subtitle, font=font(23), fill="#c3d7da")
            for i, (cam, name, color) in enumerate(
                zip(
                    cams,
                    (
                        "Previous release",
                        "Verified retry" if state["promoted"] else "Retry trial",
                    ),
                    ("#edc984", "#94e8d1"),
                    strict=True,
                )
            ):
                x = 44 + i * 624
                draw.text((x, 123), name, font=font(28, True), fill=color)
                image.paste(
                    cam.show(cam.photos[t], (94, 0, 706, 600), (516, 506)),
                    (x + 20, 169),
                )
                extra = sum(tick <= t and life == 2 for tick, life in tracks[i])
                text = f"First flight   5 gates     /     Second flight   {extra}"
                draw.text((x + 19, 703), text, font=font(24, True), fill="#edf3ee")
            body = image.tobytes()
            for _ in range(n):
                writer.stdin.write(body)
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError("Flight film encoding failed")
    return dict(seconds=sum(v[3] for v in steps) / 20, cues=labels)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("movie", type=Path)
    args = cli.parse_args()
    (HERE / "film.json").write_text(
        json.dumps(make(args.games, args.movie), indent=2) + "\n"
    )
