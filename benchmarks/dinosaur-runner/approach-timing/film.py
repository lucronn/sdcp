"""Render the original organizer pictures at matched times around the first collision."""
import argparse
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

from score import Recording, duration


def font(size, *, bold=False):
    face = "Arial Bold.ttf" if bold else "Arial.ttf"
    linux = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for name in (Path("/System/Library/Fonts/Supplemental") / face, Path("/usr/share/fonts/truetype/dejavu") / linux):
        if name.is_file():
            return ImageFont.truetype(str(name), size)
    raise FileNotFoundError("Arial or DejaVu Sans is required")


def film(archives, course, output):
    roles = ("release", "trial")
    games = [Recording(archives / f"{course}-{r}.tar.xz") for r in roles]
    scores = json.loads((archives / (course + ".json")).read_bytes())["runs"]
    end = min(r["first_game_over"] for r in scores.values() if r["first_game_over"] is not None)
    last = min(max(g.images) for g in games)
    lo, hi = max(1, end - 55), min(last, end + 36)
    # Each entry is an original organizer frame and its corresponding playback caption.
    timeline = [(n, "Real time") for n in range(max(1, lo - 65), hi + 1)]
    for n in range(lo, hi + 1):
        if (n == end - 8 and n in games[0].controls and games[0].images[n] == games[1].images[n]
                and games[0].controls[n] != games[1].controls[n]):
            timeline.extend([(n, "Same picture  /  Different input")] * 28)
        timeline.extend([(n, "Slow motion  /  0.25×")] * 4)
    timeline.extend([(last, "End of the two-minute run" if duration(course) == 120 else "End of the one-minute run")] * 60)
    colors = ("#aacbee", "#92dbb4")
    title, head, label, small = font(40, bold=True), font(28, bold=True), font(22), font(18)
    output.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "1280x720",
               "-framerate", "20", "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "19",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for index, (frame, mode) in enumerate(timeline):
            canvas = Image.new("RGB", (1280, 720), "#16232a")
            paint = ImageDraw.Draw(canvas)
            paint.text((36, 23), "Dinosaur  /  Timing the next jump", font=title, fill="white")
            paint.text((38, 80), mode, font=label, fill="#c7d2d5")
            paint.text((1244, 80), f"Game clock   {frame/20:05.2f} s", font=label, fill="white", anchor="ra")
            for col, (game, name, role) in enumerate(zip(games, ("Released player", "Landing forecast after any jump"), roles, strict=True)):
                x = 36 + col * 620
                picture = game.picture(frame).convert("RGB")
                paint.text((x, 138), name, font=head, fill=colors[col])
                canvas.paste(picture.crop((0, 45, 800, 278)).resize((587, 171), Image.Resampling.LANCZOS), (x, 187))
                paint.text((x, 382), "Runner close-up", font=small, fill="#c7d2d5")
                decision = game.controls[max(4, frame - frame % 4)]
                if index < len(timeline) - 60:
                    action_label = "Jump queued" if decision[0] == "sequence" else "Wait" if decision[0] == "skip" else decision[0]
                    paint.text((x + 587, 380), action_label, font=label, fill=colors[col], anchor="ra")
                canvas.paste(picture.crop((0, 58, 460, 266)).resize((587, 265), Image.Resampling.NEAREST), (x, 411))
                if index >= len(timeline)-60:
                    row = scores[role]
                    paint.rectangle((x, 411, x + 586, 675), fill="#21333b")
                    paint.text((x+18, 480), f"{row['groups']} groups cleared", font=title, fill="white")
                    finish = (f"First collision at {row['first_game_over']/20:.2f} s"
                              if row['first_game_over'] is not None else "Still running at the time limit")
                    paint.text((x+20, 552), finish, font=label, fill=colors[col])
            process.stdin.write(canvas.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("The film encoder failed")
    return {"course":course, "frames":len(timeline), "fps":20, "duration_seconds":len(timeline)/20,
            "first_impact_frame":end, "last_camera_frame":last}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archives", type=Path)
    p.add_argument("course")
    p.add_argument("output", type=Path)
    a = p.parse_args()
    print(json.dumps(film(a.archives, a.course, a.output), indent=2))
