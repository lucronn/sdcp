"""Show the first fork and the four-minute peaks using the untouched Ubuntu cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "nearby-exit"
sys.path.insert(0, str(OLD))
import film
from check import read, turns
from restore_pair import restore_member

SIDES = (("earlier", "Earlier route", film.ORANGE), ("detour", "Battery detour", film.MINT))
STAMP = "NOVEMBER 26     /     UBUNTU     /     "
FPS = 10


def select(study, assets, requested):
    index = read(study / "archives.json")
    game = index["pairs"]["ubuntu-nov26"]
    archive = restore_member(game["practice-records.tar.gz"], index, assets)
    stream = restore_member(game["trial-decisions.zst"], index, assets)
    with tarfile.open(archive) as files:
        rows = turns(files, "trial")
    shots = {r["frame"]: (r, jpeg) for r, jpeg in film.frames(stream, rows) if r["frame"] in requested}
    assert set(shots) == requested
    return shots


def plate(shots, tick, title, lead, speed):
    image, draw = film.canvas(title, lead, STAMP + speed)
    for side, (role, _, _) in enumerate(SIDES):
        end = 580 if role == "earlier" else 620
        data = shots[role][min(tick, end)]
        pos = data[0]["maze_tiles"].index("@")
        # Pan between two fixed rooms as the players cross the hallway.
        x = 9 + min(8, max(0, (tick - 476) // 4))
        y = 3 + min(4, max(0, pos // 30 - 4))
        film.pane(image, draw, side, data, 30 * y + x, end, sides=SIDES)
    return image


def revisit(shots, split, offset):
    title = "Same room. Six extra units of charge."
    lead = "On floor 12, the player with less charge goes after the pink flower. Watch the other one."
    if offset == 24:
        title = "Back to 15 each."
        lead = "The earlier player gets the flower. The new one goes up, down and up again."
    image, draw = film.canvas(title, lead, STAMP + ("PAUSED" if offset in (0, 24) else "HALF SPEED"))
    for side, (role, _, _) in enumerate(SIDES):
        data = shots[role][split[role] + offset]
        film.pane(image, draw, side, data, 369, None, sides=SIDES)
    return image


def deadline(shots, clock, peaks, offset):
    title = "The last flower came down to 0.2 seconds."
    lead = "Same board and counters. With 1.4 seconds left, grab the flower. With 1.2, take the stairs."
    if offset:
        title = "Watch the nutrient count."
        lead = "The earlier player picks up the flower and just makes the stairs."
    image, draw = film.canvas(title, lead, STAMP + ("PAUSED" if not offset else "SLOW MOTION"))
    for side, (role, _, _) in enumerate(SIDES):
        end = peaks[role]["frame"]
        tick = min(clock[role]["frame"] + offset, end)
        film.pane(image, draw, side, shots[role][tick], 396, end, sides=SIDES)
    return image


def movie(original, ubuntu, destination):
    result = read(HERE / "results.json")
    games = result["games"]
    assert result["fork"]["first_changed_frame"] == 400
    assert result["pickup"][-1]["frame"] == 456
    assert [games[key]["floor_three"]["frame"] for key, _, _ in SIDES] == [580, 620]
    assert [games[key]["floor_three"]["nutrients"] for key, _, _ in SIDES] == [3, 4]
    peaks = {k: games[k]["peak"] for k, _, _ in SIDES}
    finish = max(p["frame"] for p in peaks.values())
    split = {k: seq[0]["frame"] for k, seq in result["floor_twelve"].items()}
    clock = result["floor_thirty"]
    shots = {}
    for (role, _, _), folder, cache in zip(SIDES, (OLD, HERE), (original, ubuntu), strict=True):
        peak = peaks[role]
        ticks = set(range(392, games[role]["floor_three"]["frame"] + 1, 4))
        ticks.update(range(clock[role]["frame"], peak["frame"] + 1, 4))
        ticks.add(peak["frame"])
        ticks.update(range(split[role], split[role] + 25, 4))
        shots[role] = select(folder, cache, ticks)
        assert sha256(shots[role][peak["frame"]][1]).hexdigest() == peak["sha256"]
    assert shots["earlier"][400][1] == shots["detour"][400][1]
    assert [shots[k][400][0]["key"] for k in shots] == ["ArrowUp", "ArrowLeft"]
    assert shots["earlier"][split["earlier"]][0]["maze_tiles"] == shots["detour"][split["detour"]][0]["maze_tiles"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(destination)]
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        def hold(image, n):
            nonlocal count
            data = image.tobytes()
            for _ in range(n):
                encoder.stdin.write(data)
            count += n

        for tick in (392, 396, 400):
            hold(plate(shots, tick, "I sent it the long way.",
                       "Both players see the same maze. On the right, a battery can pay for six more steps.",
                       "PAUSED" if tick == 400 else "HALF SPEED"), 32 if tick == 400 else 4)
        for tick in range(404, 460, 4):
            hold(plate(shots, tick, "Watch the pink flower.",
                       "A flower adds one nutrient. Every floor multiplies its value.", "HALF SPEED"), 4)
        hold(plate(shots, 456, "One more nutrient and 17 more charge.",
                   "The player on the right picked up the flower at 22 seconds and the battery at 22.8.",
                   "PAUSED"), 32)
        for tick in range(460, 620, 4):
            hold(plate(shots, tick, "What did that cost?",
                       "Each camera stops when its player reaches floor 3.", "2× SPEED"), 1)
        hold(plate(shots, 620, "Two seconds.",
                   "The detour reached floor 3 with one more nutrient and seven extra units of charge.",
                   "FIRST ARRIVALS"), 38)
        for offset in range(0, 28, 4):
            hold(revisit(shots, split, offset), 30 if offset in (0, 24) else 4)
        for offset in range(0, 28, 4):
            hold(deadline(shots, clock, peaks, offset), 46 if offset == 0 else 6)
        a, b = (peaks[k] for k, _, _ in SIDES)
        title = f"{a['score']:,} vs. {b['score']:,} points."
        lead = (f"One nutrient on floor 31 was worth 31 points. The current player scored "
                f"{games['selected']['peak']['score']:,}. I kept it.")
        hold(film.overview(shots, finish, peaks, "UBUNTU", freeze=True, sides=SIDES,
                           heading=(title, lead, STAMP + "BEST SCORES")), 52)
    if encoder.returncode:
        raise RuntimeError("Encoding failed")
    return dict(seconds=count / FPS, sha256=sha256(destination.read_bytes()).hexdigest(),
                cameras={k: {str(n): row["image_sha256"] for n, (row, _) in items.items()}
                         for k, items in shots.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("original", "ubuntu", "destination"):
        cli.add_argument(name, type=Path)
    print(json.dumps(movie(**vars(cli.parse_args())), indent=2))
