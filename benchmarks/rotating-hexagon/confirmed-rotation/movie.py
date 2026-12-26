"""Render the observed rotation and all first-pair results from the original game cameras."""

from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import GREEN, INK, MUTED, PAPER, text
from records import photo, read, timeline

ROLES = ("release", "trial")
LABELS = ("Released notebook", "Picture-confirmed turn")


def render(root, output):
    results = read(HERE / "results.json")
    boards = results["boards"]
    footage = {}
    for name in boards:
        for role in ROLES:
            camera = root / name / "evidence/first" / role
            footage[name, role] = (camera / "pictures", timeline(camera)[1])

    @lru_cache(maxsize=36)
    def shot(name, role, frame, close=False):
        folder, frames = footage[name, role]
        raw = photo(folder, frames[frame])
        if close:
            w, h = raw.size
            raw = raw.crop((w // 2 - 312, h // 2 - 224, w // 2 + 228, h // 2 + 244))
        return raw.resize((508, 440 if close else 445), Image.Resampling.LANCZOS)

    diagnostic = boards["june"]
    first = diagnostic["first_change"]
    assert first["same_picture"] and first["release"] == ["skip", {}]
    event = next(
        e
        for e in diagnostic["players"]["trial"]["early_turns"]
        if e["frame"] == first["frame"]
    )
    camera_end = event["frame"]
    camera_start = event["first_arrow_frame"]
    landings = read(HERE / "landings.json")["june"]
    assert (event["key"], event["incoming_lane"], event["incoming_color"]) == (
        "ArrowLeft",
        4,
        5,
    )
    assert event["current_picture"] == read(HERE / "original.json")["trial"]["picture"]
    actions = {}

    for role in ROLES:
        folder = root / "june/evidence/first" / role
        actions[role] = {
            t["frame"]: t
            for t in map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
        }
    later = next(
        v["frame"]
        for k, v in actions["release"].items()
        if k > camera_end and v["tool"] != "skip"
    )
    assert actions["release"][later]["params"] == {"key": event["key"]}
    fresh = [name for name in boards if name != "june"]

    def score(name, role):
        return boards[name]["players"][role]["score"]["value"]

    def delta(name):
        return score(name, "trial") - score(name, "release")

    spotlight = max(fresh, key=lambda n: abs(delta(n)))
    fps = 20
    output.parent.mkdir(parents=True, exist_ok=True)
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
        str(fps),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for tick in range(660):
            canvas = Image.new("RGB", (1280, 720), PAPER)
            draw = ImageDraw.Draw(canvas)

            def header(title, subtitle):
                text(draw, (47, 30), title, 43, True)
                text(draw, (49, 95), subtitle, 25, color=MUTED)

            def panel(i, label, picture, caption):
                x = 70 + i * 628
                text(draw, (x, 153), label, 27, True, color=GREEN if i else INK)
                canvas.paste(picture, (x, 197))
                text(draw, (x, 660), caption, 23, True, color=GREEN if i else INK)

            if tick < 110:
                header(
                    "When can the player turn again?",
                    "A green block is falling from the lower left. Two left turns will line up the greens.",
                )
                panel(
                    0,
                    "Before the first turn",
                    shot("june", "trial", camera_start, True),
                    f"{camera_start / 20:.2f} s   ·   First arrow",
                )
                panel(
                    1,
                    "One turn later",
                    shot("june", "trial", camera_end, True),
                    f"{camera_end / 20:.2f} s   ·   One more turn needed",
                )
            elif tick < 244:
                if tick < 148:
                    frame = camera_start + (tick - 110) // 5
                elif tick < 187:
                    frame = camera_end
                elif tick < 207:
                    frame = camera_end + (tick - 187) // 5
                else:
                    frame = min(
                        later + (tick - 207) // 2,
                        landings["release"]["first_stable_frame"],
                    )
                header(
                    "The same June board, side by side",
                    "The trial can turn again once two pictures agree that the first turn landed.",
                )
                for i, role in enumerate(ROLES):
                    active = [
                        (k, v)
                        for k, v in actions[role].items()
                        if camera_start <= k <= frame and v["tool"] == "press_key"
                    ]
                    last, _ = active[-1]
                    number = len(active)
                    if camera_end <= frame < later and role == "release":
                        caption = f"{frame / 20:.2f} s   ·   Waiting for the timer"
                    elif frame >= landings[role]["first_stable_frame"]:
                        caption = (
                            f"Turn 2 visible at {landings[role]['stable_s']:.2f} s"
                        )
                    else:
                        caption = f"{frame / 20:.2f} s   ·   Turn {number} sent at {last / 20:.2f} s"
                    panel(i, LABELS[i], shot("june", role, frame), caption)
            elif tick < 324:
                frame = 2317 + tick - 244
                header(
                    "June at the two-minute limit",
                    "The release reached Game Over at 151. The trial was still playing and finished at 1,501.",
                )
                for i, role in enumerate(ROLES):
                    panel(
                        i,
                        LABELS[i],
                        shot("june", role, frame),
                        f"Game clock   {frame / 20:.2f} s",
                    )
            elif tick < 480:
                frame = 1 + round((tick - 324) * (2396 - 1) / 155)
                header(
                    f"{spotlight.title()} · the new board with the largest gain",
                    "Both notebooks played the same fresh board for two minutes. Playback is sped up.",
                )
                for i, role in enumerate(ROLES):
                    panel(
                        i,
                        LABELS[i],
                        shot(spotlight, role, frame),
                        f"Game clock   {frame / 20:.2f} s",
                    )
            else:
                header(
                    "What did the faster turn buy?",
                    "Scores from the final game pictures. Each notebook answered 599 times on each board.",
                )
                for x, v in [
                    (72, "Board"),
                    (516, "Released"),
                    (797, "Trial"),
                    (1050, "Change"),
                ]:
                    text(draw, (x, 173), v, 26, True, MUTED)
                for i, n in enumerate(boards):
                    y = 241 + i * 74
                    label = n.title() + (" · original" if n == "june" else " · fresh")
                    text(draw, (72, y), label, 31, True)
                    text(draw, (516, y), f"{score(n, 'release'):,}", 34)
                    text(draw, (797, y), f"{score(n, 'trial'):,}", 34, True)
                    diff = delta(n)
                    text(
                        draw,
                        (1050, y),
                        f"{diff:+,}" if diff else "0",
                        32,
                        True,
                        GREEN if diff > 0 else INK,
                    )
                wins, losses = results["fresh_wins"], results["fresh_losses"]
                text(
                    draw,
                    (73, 568),
                    f"Three fresh boards   ·   {wins} win, {losses} losses, {3 - wins - losses} ties",
                    28,
                    True,
                )
                text(
                    draw,
                    (73, 661),
                    "Hextris by Logan Engstrom, Garrett Finucane, Noah Moroze and Michael Yang.",
                    19,
                    color=MUTED,
                )
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    render(*map(Path, sys.argv[1:]))
