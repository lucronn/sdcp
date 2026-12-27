"""Make a synchronized comparison from the original practice cameras and verified moves."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageOps

from record import HERE, digest, read
from film import font

SIZE = (1536, 864)
INK, MUTED = "#182828", "#495c59"
TEAL, RUST = "#006a52", "#984121"
FPS = 20


def track(path, card):
    assert digest(path) == card["archive_sha256"]
    with tarfile.open(path) as recording:
        camera = json.load(recording.extractfile("game/pictures.json"))
        turns = [json.loads(line) for line in recording.extractfile("game/turns.jsonl")]
        frames = {round(t*20): key for turn in camera for t, key in turn["recent"]}
        pictures = {key: recording.extractfile("game/pictures/" + key + ".jpg").read()
                    for key in set(frames.values())}
    assert all(sha256(data).hexdigest() == key for key, data in pictures.items())
    assert len(frames) == card["camera_frames"] and frames[1] == card["first_photo"]
    assert card["moves_verified"] and card["complete_schedule"]

    inputs = []
    for order, after in zip(turns, turns[1:]):
        if order["tool"] == "skip":
            continue
        receipt = after["previous"]
        assert receipt["ok"] and receipt["tool"] == order["tool"] and receipt["frame"] == after["frame"]
        label = order["params"]["key"].replace("Arrow", "") if order["tool"] == "press_key" else "Click +"
        inputs.append((receipt["frame"], label))

    @lru_cache(maxsize=4)
    def photo(key):
        with Image.open(BytesIO(pictures[key])) as raw:
            return ImageOps.contain(raw.convert("RGB"), (702, 428), Image.Resampling.LANCZOS)

    def view(n):
        latest = next((key for f, key in reversed(inputs) if f <= n), None)
        return photo(frames[n]), frames[n], card, latest

    return view


def timeline(finish):
    # Each cut changes playback speed, without dropping a section of game time.
    n = 1
    yield n, 0, 22
    while n < finish:
        if n < 40:
            step, copies = 1, 2
        elif n < 246 or finish - n <= 65:
            step, copies = 3, 1
        else:
            step, copies = 7 if finish > 1500 else 4, 1
        yield n, step / copies, copies
        n = min(n + step, finish)
    yield finish, 0, 56


def draw_frame(tracks, n, speed, count):
    canvas = Image.new("RGB", SIZE, "#f4f2eb")
    draw = ImageDraw.Draw(canvas)

    def text(x, y, words, size, color=INK, bold=False, right=False):
        draw.text((x, y), words, fill=color, font=font(size, bold), anchor="rm" if right else "lm")

    text(45, 42, "SDCP   /   TOWER OF HANOI", 23, TEAL, True)
    speed_text = f"{speed:g}× speed" if speed else "Paused"
    text(1490, 42, f"Game time   {n/20:.2f} s     /     {speed_text}", 23, MUTED, right=True)
    number = {5: "five", 6: "six"}[count]
    text(42, 107, f"Move {number} rings to the rightmost peg.", 53, bold=True)
    hashes = []
    for i, view in enumerate(tracks):
        image, key, card, latest = view(n)
        hashes.append(key)
        x = 44 + 746 * i
        finished = card["finished_stack"]
        done = n >= finished["frame"]
        size = next(row["count"] for row in reversed(card["setup"]) if row["frame"] <= n)
        moves = sum(row["frame"] <= n for row in card["transfers"])
        label = "Updated player" if i else "Previous player"
        color = (TEAL if card["completed"] else RUST) if done else INK
        text(x, 194, label, 32, bold=True)
        input_text = f"Last input   {latest}" if latest else "Awaiting first input"
        text(x+702, 194, input_text, 23, MUTED, right=True)
        draw.rectangle((x, 230, x+701, 657), fill="black")
        left, top = x+(702-image.width)//2, 230+(428-image.height)//2
        canvas.paste(image, (left, top))
        for click in card["clicks"]:
            effect = click["receipt"]["frame"]
            if effect <= n < effect+6:
                w, h = read_dimensions(card["case"])
                cx, cy = click["point"]
                draw.circle((left+cx*image.width/w, top+cy*image.height/h),
                            radius=18, outline="#60f2c3", width=3)
        if done:
            message = f"{size} rings moved in {moves} drops"
            fine = (f"Minimum moves, finished at {finished['seconds']:.2f} s"
                    if card["minimum_met"] else f"Stopped at {finished['seconds']:.2f} s, short by {count-size} rings")
        elif size < count and not moves and latest in (None, "Click +"):
            message = f"{size} of {count} rings ready"
            fine = "The game starts with three rings"
            if size > 3:
                fine = "One ring added" if size == 4 else f"{size-3} rings added"
        else:
            message = f"{moves} of {2**size - 1} moves"
            fine = f"Moving {size} rings" if size == count else f"Moving {size} rings, short by {count-size}"
        text(x, 712, message, 35, color, True)
        text(x, 757, fine, 24, MUTED)
    draw.line((44, 800, 1492, 800), fill="#bccac4", width=2)
    text(44, 831, "Original game pictures   /   Same instructions and starting board", 21, MUTED)
    text(1492, 831, "Each drop checked against the camera", 21, TEAL, True, True)
    return canvas, hashes


@lru_cache
def read_dimensions(case):
    return read(HERE / "cases.json")[case]["viewport"]


def render(tracks, cards, output):
    old, new = cards
    assert old["first_photo"] == new["first_photo"] and old["seed"] == new["seed"]
    assert old["requested_count"] == new["requested_count"] and old["finishing_count"] == 3
    assert not old["completed"] and new["minimum_met"]
    count = new["requested_count"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "1536x864", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
           "-threads", "2", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(output)]
    rows = []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for n, speed, copies in timeline(new["finished_stack"]["frame"]):
            frame, hashes = draw_frame(tracks, n, speed, count)
            raw = frame.tobytes()
            for _ in range(copies):
                encoder.stdin.write(raw)
            rows.append([n, speed, copies, *hashes])
        encoder.stdin.close()
        if encoder.wait():
            raise ValueError("Encoding failed")
    return dict(sha256=digest(output), fps=FPS, frames=sum(row[2] for row in rows),
                fields=["game_frame", "speed", "copies", "selected_jpeg", "trial_jpeg"], source=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("recordings", type=Path)
    cli.add_argument("host", choices=["ubuntu", "mac"])
    cli.add_argument("case", choices=["five", "six"])
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    pin = read(HERE / "archives.json")["games"][args.host]
    assert digest(args.recordings) == pin["sha256"]
    host = read(HERE / "results.json")[args.host]
    names = [role + "-" + args.case for role in ("selected", "trial")]
    with TemporaryDirectory() as scratch, ZipFile(args.recordings) as bundle:
        cards = [host[name] for name in names]
        tracks = [track(Path(bundle.extract(name + ".tar.gz", scratch)), host[name]) for name in names]
        report = render(tracks, cards, args.output)
        print(json.dumps(dict(host=args.host, case=args.case, **report), indent=2))
