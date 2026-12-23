"""Show the first changed turn, the two diverging games and all four photographed scores."""

from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from records import photo, read, timeline
from film import GREEN, INK, MUTED, PAPER, text

ROLES = ("release", "trial")


def move(steps):
    if not steps:
        return "Wait"
    return "Turn right" if steps > 0 else "Turn left"


def render(root, target):
    report = read(HERE / "results.json")
    choices = read(HERE / "first-choices.json")
    courses = report["courses"]
    roles = ("Nearest block", "Nearby group")
    rows = {n: r["attempts"][r["used"]] for n, r in courses.items()}
    assert all(
        rows[n]["controls"]["matching"] == 599
        and rows[n]["pictures"]["matching"] == 2396
        for n in ("june", "september")
    )
    cameras = {}
    for n, result in courses.items():
        for role in ROLES:
            f = root / n / "evidence" / result["used"] / role
            _, frames = timeline(f)
            cameras[n, role] = f / "pictures", frames

    def pic(n, r, t):
        folder, frames = cameras[n, r]
        return photo(folder, frames[t])

    example = "august"
    row = choices[example]
    checkpoints = read(HERE / "score-checkpoints.json")
    before, after = checkpoints
    assert before["frame"] == row["frame"]
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1280x720",
        "-framerate",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "19",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(target),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for tick in range(600):
            canvas = Image.new("RGB", (1280, 720), PAPER)
            d = ImageDraw.Draw(canvas)
            if tick < 120:
                t = row["frame"]
                text(d, (44, 28), "Two blue blocks are about to land.", 46, True)
                text(
                    d,
                    (47, 99),
                    f"{example.title()} board at {t / 20:.2f} seconds. Both players see this picture.",
                    24,
                    color=MUTED,
                )
                board = pic(example, "release", t).resize(
                    (544, 476), Image.Resampling.LANCZOS
                )
                mark = ImageDraw.Draw(board)
                width, height = row["markers"]["size"]
                for x, y in row["markers"]["pixels"]:
                    xp, yp = x * board.width / width, y * board.height / height
                    mark.ellipse(
                        (xp - 10, yp - 10, xp + 10, yp + 10), outline="white", width=4
                    )
                    mark.ellipse(
                        (xp - 12, yp - 12, xp + 12, yp + 12), outline="#202327", width=2
                    )
                canvas.paste(board, (50, 169))
                for i, (r, label) in enumerate(zip(ROLES, roles)):
                    y = 194 + i * 184
                    text(d, (655, y), label, 28, True, color=MUTED)
                    text(
                        d,
                        (655, y + 48),
                        move(row[r]["steps"]),
                        45,
                        True,
                        color=GREEN if i else INK,
                    )
                    text(
                        d,
                        (655, y + 111),
                        f"{row[r]['projected']} blocks expected to clear",
                        27,
                    )
                text(
                    d,
                    (48, 670),
                    "The circles mark the two incoming blocks.",
                    22,
                    color=MUTED,
                )
            elif tick < 440:
                if tick < 200:
                    n = example
                    at = row["frame"] + tick - 120
                    title = "The next four seconds, at game speed"
                    subtitle = (
                        f"At {after['frame'] / 20:.2f} s, the scores in the center are "
                        f"{after['release']['points']} on the left and {after['trial']['points']} on the right."
                    )
                else:
                    second = tick >= 320
                    n = "october" if second else "august"
                    start = 320 if second else 200
                    common = sorted(cameras[n, "release"][1].keys() & cameras[n, "trial"][1].keys())
                    at = common[round((tick - start) * (len(common) - 1) / 119)]
                    title = f"{n.title()} · a familiar two-minute board"
                    subtitle = "Both games at 20× speed. Same starting board, same time limit."
                text(d, (44, 26), title, 46, True)
                text(
                    d,
                    (47, 94),
                    subtitle,
                    25,
                    color=MUTED,
                )
                for i, (r, label) in enumerate(zip(ROLES, roles)):
                    x = 56 + i * 620
                    text(d, (x, 146), label, 29, True, color=GREEN if i else INK)
                    canvas.paste(
                        pic(n, r, at).resize((522, 457), Image.Resampling.LANCZOS),
                        (x, 194),
                    )
                text(d, (46, 670), f"Game clock   {at / 20:.2f} s", 22, color=MUTED)
            else:
                text(d, (46, 33), "What the game actually scored", 47, True)
                text(
                    d,
                    (49, 109),
                    "Final pictured score after two minutes on each board.",
                    25,
                    color=MUTED,
                )
                for x, label in [
                    (65, "Board"),
                    (594, "Nearest block"),
                    (930, "Nearby group"),
                ]:
                    text(d, (x, 186), label, 28, True, color=MUTED)
                for i, n in enumerate(("august", "october", "june", "september")):
                    y = 254 + 77 * i
                    text(
                        d,
                        (65, y),
                        n.title() + (" · new" if i >= 2 else " · familiar"),
                        34,
                        True,
                    )
                    for x, r in zip((594, 930), ROLES):
                        value = rows[n]["players"][r]["score"]["value"]
                        text(
                            d,
                            (x, y),
                            f"{value:,}" if value is not None else "Unread",
                            37,
                            True,
                        )
                text(
                    d,
                    (64, 615),
                    "On both new boards, all 599 moves and all 2,396 pictures matched.",
                    24,
                    color=MUTED,
                )
                text(
                    d,
                    (64, 666),
                    "Hextris by Logan Engstrom, Garrett Finucane, Noah Moroze and Michael Yang.",
                    20,
                    color=MUTED,
                )
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
