"""Show exactly which keys the organizer reported on each of the matched October flight cameras."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import Camera, font


def render(games, target, result):
    roles = ("held", "neutral")
    rows = [result["courses"][role] for role in roles]
    cameras = [Camera(games / ("B-" + role)) for role in roles]
    receipts = [
        {
            p["frame"]: p["held"]["keys"]
            for p in json.loads((c.folder / "pictures.json").read_bytes())
        }
        for c in cameras
    ]
    confirmed = rows[1]["evidence"]["release_commands"][0]
    press = rows[1]["evidence"]["request"]["frame"]
    obs_after = press + 4
    shots = []

    def clip(frame, title, subtitle, duration=1):
        shots.append((frame, title, subtitle, duration))

    def cue(name):
        cues[name] = sum(n for tick, title, sub, n in shots) / 20

    cues = {}
    first_loss = rows[0]["score"]["endings"][0]["frame"]
    clip(
        first_loss,
        "Does letting go of W help?",
        "October practice    /    Both planes have just crashed after the same five gates.",
        48,
    )
    cue("release")
    clip(
        confirmed["frame"] + 4,
        "One pilot lets go of W",
        "The held-key reports now differ. Both pilots can still read the retry prompt.",
        54,
    )
    for t in range(confirmed["frame"] + 4, obs_after, 2):
        clip(
            t,
            "Waiting on the same prompt",
            f"Game clock {t / 20:.2f} s    /    2× speed",
        )
    cue("space")
    clip(
        obs_after,
        "Both pilots press Space",
        "The organizer reports Space on both sides. Only the left pilot is also holding W.",
        60,
    )
    resets = [
        row["evidence"]["session"]["reset"]["frame"]
        for row in rows
        if row["evidence"]["session"]["reset"]
    ]
    later = [
        gate for row in rows for gate in row["score"]["passages"] if gate["attempt"] > 1
    ]
    inside = min((gate["inside"]["frame"] for gate in later), default=None)
    for t in range(obs_after, 897):
        if resets and t == min(resets):
            cue("reset")
            clip(
                t,
                "The score goes back to zero",
                f"First pictured reset    /    Game clock {t / 20:.2f} s",
                38,
            )
        if t == inside:
            cue("gate")
            clip(
                t,
                "Inside a gate on the second flight",
                f"The camera shows the plane between the two rims at {t / 20:.2f} seconds.",
                45,
            )
        if (t - obs_after) % 4:
            continue
        clip(
            t,
            "Does either plane start again?",
            f"Game clock {t / 20:.2f} s    /    4× speed",
        )
    cue("result")
    extra = [sum(p["attempt"] > 1 for p in row["score"]["passages"]) for row in rows]
    if not any(extra):
        title = "Neither pilot clears another gate"
    elif extra[0] == extra[1]:
        title = f"Both pilots clear {extra[0]} more " + (
            "gate" if extra[0] == 1 else "gates"
        )
    else:
        title = f"New gates    /    Held {extra[0]}    /    Released {extra[1]}"
    clip(
        896,
        title,
        "Both games ran for 45 seconds. The clocks and controls above come from the organizer.",
        66,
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
        target,
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for tick, title, sub, repeat in shots:
            image = Image.new("RGB", (1280, 760), "#122626")
            draw = ImageDraw.Draw(image)
            draw.text((38, 20), title, font=font(40, True), fill="#fff1d6")
            draw.text((39, 78), sub, font=font(23), fill="#c6dbd6")
            for index, (camera, which, keys) in enumerate(
                zip(cameras, ("Keep W down", "Let go of W"), receipts, strict=True)
            ):
                x = 46 + index * 625
                draw.text(
                    (x, 124),
                    which,
                    font=font(28, True),
                    fill=("#edc880", "#8ce6d2")[index],
                )
                image.paste(
                    camera.show(camera.photos[tick], (65, 0, 735, 600), (520, 466)),
                    (x + 17, 173),
                )
                frame = max(4, tick - tick % 4)
                state = keys[frame]
                draw.text(
                    (x + 18, 659),
                    f"Held keys at {frame / 20:.2f} s",
                    font=font(20),
                    fill="#c6dbd6",
                )
                for offset, key in ((0, "w"), (84, "Space")):
                    left = x + 18 + offset
                    width = 65 if key == "w" else 105
                    active = key in state
                    draw.rounded_rectangle(
                        (left, 693, left + width, 741),
                        radius=8,
                        fill="#f2d298" if active else "#26393a",
                        outline="#f2d298" if active else "#839895",
                        width=2,
                    )
                    draw.text(
                        (left + width / 2, 717),
                        key.upper(),
                        font=font(22, True),
                        anchor="mm",
                        fill="#17282c" if active else "#b1c2c0",
                    )
                gates = sum(
                    p["after"]["frame"] <= tick
                    for p in rows[index]["score"]["passages"]
                )
                draw.text(
                    (x + 251, 704),
                    f"{gates} gates cleared",
                    font=font(23, True),
                    fill="#e7efe9",
                )
            body = image.tobytes()
            for _ in range(repeat):
                process.stdin.write(body)
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Could not encode the paired flight")
    return dict(seconds=sum(n for *_, n in shots) / 20, cues=cues)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("movie", type=Path)
    args = cli.parse_args()
    result = json.loads((HERE / "results.json").read_bytes())
    assert result["registered_pair"]
    (HERE / "film.json").write_text(
        json.dumps(render(args.games, args.movie, result), indent=2) + "\n"
    )
