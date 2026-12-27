"""Compare the actual first-floor chases and the pictured scores from the Ubuntu games."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

from chase_results import HERE, replay, source
from repeat import pictures

sys.path.insert(0, str(HERE.parent / "nearby-exit"))
import film

SIDES = (("selected", "Current SDCP", film.ORANGE), ("ubuntu", "With chase memory", film.MINT))
STAMP = "NOVEMBER 28     /     UBUNTU     /     "
FPS = 10
BOX = (315, 456, 1015, 876)


def sample(host, folder, game):
    """Read only the frames used in the edit and check their hashes."""
    rows, card, name, index = source(host, folder)
    assert card == game["game"]
    requested = {card["peak"]["frame"]: card["peak"]["sha256"]}
    attempt = game["attempt"]
    events = attempt["moves"] + attempt["entries"]
    if host == "selected":
        events += game["earlier"]["moves"][:4]
    requested.update({e["frame"]: e["jpeg"] for e in events})
    chosen = {r["frame"]: (r, raw) for r, raw in pictures(name, index, folder, rows) if r["frame"] in requested}
    assert {f: sha256(raw).hexdigest() for f, (_, raw) in chosen.items()} == requested
    return chosen


def tile(x, position):
    row, column = divmod(position, 30)
    size = 1000 / 22
    cx = 800 + (column - 14.5) * size
    cy = 500 + (row - 9.5) * size
    return (round(x + (cx - BOX[0]) * 660 / (BOX[2] - BOX[0])),
            round(300 + (cy - BOX[1]) * 396 / (BOX[3] - BOX[1])))


def pane(image, draw, slot, pair, name, label, *, trail=()):
    row, raw = pair
    color = SIDES[slot][2]
    x = 48 + slot * 684
    draw.rectangle((x, 232, x + 659, 762), fill=film.INK)
    film.text(draw, x + 20, 266, name, 28, color, True, width=435)
    film.text(draw, x + 638, 266, f"{row['seconds']:.1f} s", 26, film.PAPER, anchor="rm")
    with Image.open(BytesIO(raw)) as source_image:
        crop = source_image.crop(BOX).resize((660, 396), Image.Resampling.LANCZOS)
    image.paste(crop, (x, 300))
    px, py = tile(x, row["maze_tiles"].index("@"))
    assert x + 23 < px < x + 637 and 323 < py < 673
    draw.rounded_rectangle((px - 21, py - 21, px + 21, py + 21), 6, outline=color, width=3)
    for n, cell in enumerate(trail, 1):
        cx, cy = tile(x, cell)
        draw.ellipse((cx - 15, cy - 15, cx + 15, cy + 15), fill=film.INK, outline=film.MINT, width=2)
        film.text(draw, cx, cy, str(n), 19, film.MINT, True, "mm")
    film.text(draw, x + 20, 728, label, 26, color, True, width=344)
    hud = row["hud"]
    film.text(draw, x + 638, 728, f"{hud['battery']} charge   /   {hud['nutrients']} nutrients",
              25, film.PAPER, anchor="rm")


def recall(shots, results, i):
    past = results["selected"]["earlier"]["moves"]
    start = results["ubuntu"]["attempt"]["moves"][0]
    trail = [m["flowers"][0] for m in past[1:i + 1]]
    image, draw = film.canvas("Watch the red flower.", "I saw it move right, down, down on an earlier try.",
                              STAMP + "MEMORY")
    pane(image, draw, 0, shots["selected"][past[i]["frame"]], "Earlier attempt", "Recorded path")
    pane(image, draw, 1, shots["ubuntu"][start["frame"]], "Same spot on the retry", "Earlier positions", trail=trail)
    return image


def race(shots, results, i, title, line):
    image, draw = film.canvas(title, line, STAMP + "TURN BY TURN")
    for slot, (host, name, _) in enumerate(SIDES):
        moves = results[host]["attempt"]["moves"]
        n = min(i, len(moves) - 1)
        move = moves[n]
        status = "Caught" if move["nutrients"] == 4 else move["key"].removeprefix("Arrow")
        label = f"{n} moves   /   {status}" if n != 1 else f"1 move   /   {status}"
        pane(image, draw, slot, shots[host][move["frame"]], name, label)
    return image


def arrival(shots, results, floor, title, line):
    image, draw = film.canvas(title, line, STAMP + "ON ARRIVAL")
    for slot, (host, _, _) in enumerate(SIDES):
        event = next(e for e in results[host]["attempt"]["entries"] if e["floor"] == floor)
        pair = shots[host][event["frame"]]
        film.pane(image, draw, slot, pair, event["position"], event["frame"], sides=SIDES)
    return image


def scenes(shots, results):
    baseline, new = (results[host]["attempt"] for host, _, _ in SIDES)
    assert baseline["turns"] == 17 and new["turns"] == 4
    assert [a["entries"][0]["battery"] for a in (baseline, new)] == [25, 37]
    split = new["moves"][0]["frame"]
    assert shots["selected"][split][1] == shots["ubuntu"][split][1]
    assert [m["flowers"] for m in new["moves"][:4]] == [[338], [339], [369], [399]]
    for turn, duration in enumerate((15, 9, 9, 22)):
        yield recall(shots, results, turn), duration
    yield race(shots, results, 0, "Same screen. Different move.",
               "On the left, I chase it. On the right, I head for the spot I remember."), 32
    for turn in range(1, 5):
        yield race(shots, results, turn, "Four moves to catch it.",
                   "SDCP checks each new picture. If the flower turns away, the shortcut is off."), 9 if turn < 4 else 25
    for turn in range(5, 18):
        yield race(shots, results, turn, "Still chasing.",
                   "I paused the right side at the catch. The original chase took 13 extra moves."), 5
    yield race(shots, results, 17, "17 moves vs 4.",
               "Same flower. Same reward. One player spent 13 fewer moves getting it."), 27
    yield arrival(shots, results, 2, "4.8 seconds earlier. 12 more charge.",
                  "The catch left me one step farther from the stairs. I still saved 12 moves."), 35
    yield arrival(shots, results, 4, "The gap is closing.",
                  "Both have eight nutrients. I still have five extra units of charge."), 30
    a, b = [results[host]["game"]["peak"] for host, _, _ in SIDES]
    assert (a["floor"], a["nutrients"], a["score"]) == (4, 9, 36)
    assert (b["floor"], b["nutrients"], b["score"], b["battery"]) == (5, 9, 45, 0)
    title = "36 to 45 points on this board."
    line = "Nine nutrients each. I made it to floor five with exactly zero charge to spare."
    peaks = {host: results[host]["game"]["peak"] for host, _, _ in SIDES}
    yield film.overview(shots, max(p["frame"] for p in peaks.values()), peaks, "UBUNTU", freeze=True,
                        sides=SIDES, heading=(title, line, STAMP + "BEST SCORES")), 44


def encode(shots, results, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1440x810",
            "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination)]
    count = 0
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for image, duration in scenes(shots, results):
            pixels = image.tobytes()
            for _ in range(duration):
                encoder.stdin.write(pixels)
            count += duration
    if encoder.returncode:
        raise RuntimeError("Failed to encode the comparison")
    return dict(seconds=count / FPS, sha256=sha256(destination.read_bytes()).hexdigest(),
                cameras={host: {str(f): r["image_sha256"] for f, (r, _) in photos.items()}
                         for host, photos in shots.items()})


def render(selected, ubuntu, destination):
    results = replay.read(HERE / "results.json")
    shots = {host: sample(host, cache, results[host]) for host, cache in (("selected", selected), ("ubuntu", ubuntu))}
    return encode(shots, results, destination)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for option in ("selected", "ubuntu", "destination"):
        cli.add_argument(option, type=Path)
    print(json.dumps(render(**vars(cli.parse_args())), indent=2))
