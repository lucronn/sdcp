"""Show the first different steering command, the last change of line credit and the first crash."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import Path as CameraPath

from PIL import Image

from film import GREEN, HERE, MUTED, ORANGE, WHITE, label, page, paired_cameras, read, turns

RESULTS = HERE / "results/a"
ROLES = ("selected", "trial")
# Each excerpt plays at 20 Hz, except for the explicitly marked pauses.
SHOTS = ((1515, 1566, {1544: 41, 1552: 30}),
         (2655, 2701, {2688: 58}),
         (7580, 7623, {7622: 23, 7623: 81}))


def collect(reader, kit):
    sys.path[:0] = [str(reader), str(kit)]
    from agent import track_image
    from race_score import read_race_score, read_racing_line

    metadata = read(RESULTS / "off_line-archive.json")
    delta = read(RESULTS / "stripe-difference.json")
    assert delta["first_changed_command"] == 1544 and delta["first_different_picture"] == 1550
    assert delta["intervals"][-1] == dict(first=2688, last=2688, change=1, net=3)
    assert delta["difference_in_green_frames"] == 3
    assert delta["commands"][0] == ["skip", {}]
    action, program = delta["commands"][1]
    assert action == "sequence" and program["steps"] == [
        dict(keys=[], duration_frames=1), dict(keys=["ArrowLeft"], duration_frames=3),
        dict(keys=[], duration_frames=0)]
    frames = {}
    records = {}
    with paired_cameras(metadata) as archive:
        for i, role in enumerate(ROLES):
            camera = CameraPath(archive, at=role + "/off_line/")
            run = read(RESULTS / (role + "-off_line.json"))
            assert read(camera / "practice.json")["notebook_sha256"] == run["notebook"]
            turn = turns(camera)[1544 // 4 - 1]
            assert turn["frame"] == 1544 and [turn["tool"], turn["params"]] == delta["commands"][i]
            keys = {round(t * 20): k for packet in read(camera / "pictures.json") for t, k in packet["recent"]}
            assert keys[1544] == delta["picture_at_change"]
            assert keys[7623] == run["peak"]["picture"]["sha256"]
            frames[role] = {}
            records[role] = {}
            for start, end, _ in SHOTS:
                for tick in range(start, end + 1):
                    key = keys[tick]
                    jpeg = (camera / "pictures" / (key + ".jpg")).read_bytes()
                    assert sha256(jpeg).hexdigest() == key
                    screen = track_image(jpeg)
                    state, score = read_race_score(screen)
                    if tick == 7623:
                        assert state == "menu" and score == 2226 + i
                        assert jpeg == (RESULTS / (role + "-7623.jpg")).read_bytes()
                    else:
                        assert state == "racing" and score is not None
                    stripe = read_racing_line(screen) if state == "racing" else None
                    if tick == 1544:
                        assert score == 453
                    if 1551 <= tick <= 1553:
                        assert stripe == ("green", "purple")[i]
                    if tick == 2688:
                        assert stripe == ("purple", "green")[i] and score == 783 + i
                    frames[role][tick] = Image.open(BytesIO(jpeg)).convert("RGB").crop((64, 64, 576, 576))
                    records[role][tick] = dict(sha256=key, points=score, stripe=stripe)
    return frames, dict(archive=metadata["sha256"], pictures=records, shots=SHOTS)


def panel(tick, paused, frames, records):
    if tick <= 1544:
        title = "Both drivers see the same road"
        caption = "I changed how the driver measures its health. The first 385 decisions matched."
    elif tick < 2000:
        title = "The new driver steers left"
        caption = "For three frames, only the original stays on the green line. That’s 0.15 seconds of scoring time."
    elif tick < 7000:
        title = "The new driver is ahead"
        caption = "At 134.40 seconds the new driver has spent 0.15 seconds longer on green overall."
    elif tick < 7623:
        title = "Four minutes later"
        caption = "Both cars are about to hit the same obstacle."
    else:
        title = "Same crash, one point ahead"
        caption = "I checked 119,960 pictures across five pairs of races. I found one extra point."
    stamp = "PAUSED" if paused else "1×"
    canvas, draw = page(title, caption, f"ROAD A    /    {tick / 20:.2f} s    /    {stamp}")
    for i, role in enumerate(ROLES):
        x = 44 + 622 * i
        frame = frames[role][tick]
        entry = records[role][tick]
        heading = ("Original", "New")[i]
        label(draw, x, 151, heading, 23, WHITE if not i else GREEN, True)
        if tick == 7623:
            canvas.paste(frame.crop((0, 0, 512, 274)), (x, 198))
            label(draw, x, 505, f'{entry["points"]:,}', 70, GREEN if i else WHITE, True)
            label(draw, x + 207, 537, "points", 27, MUTED)
            continue
        canvas.paste(frame.resize((412, 412), Image.Resampling.LANCZOS), (x, 195))
        side = x + 433
        label(draw, side, 233, "Score", 20, MUTED)
        label(draw, side, 270, f'{entry["points"]:,}', 39, WHITE, True)
        if tick == 1544:
            label(draw, side, 388, "Next move", 20, MUTED)
            label(draw, side, 424, ("Wait", "Left")[i], 32, GREEN if i else WHITE, True)
        elif entry["stripe"] in ("green", "purple"):
            on = entry["stripe"] == "green"
            label(draw, side, 388, "Scoring", 20, MUTED)
            label(draw, side, 424, "Yes" if on else "No", 32, GREEN if on else ORANGE, True)
    return canvas


def render(reader, kit, output):
    images, report = collect(reader, kit)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
               "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
               "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as writer:
        for start, end, holds in SHOTS:
            for tick in range(start, end + 1):
                pixels = panel(tick, tick in holds, images, report["pictures"]).tobytes()
                for _ in range(holds.get(tick, 1)):
                    writer.stdin.write(pixels)
                    count += 1
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError("Encoding failed")
    return dict(sha256=sha256(output.read_bytes()).hexdigest(), frames=count,
                seconds=count / 20, fps=20, **report)


if __name__ == "__main__":
    print(json.dumps(render(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
