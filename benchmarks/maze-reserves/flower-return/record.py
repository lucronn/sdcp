"""Show the first different decision, the next landing and the two Ubuntu scores."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "flower-detour"
sys.path.insert(0, str(PREVIOUS))
from movie import film, select, STAMP, FPS, read

SIDES = (("battery", "Previous trial", film.ORANGE), ("junction", "New trial", film.MINT))


def compare(shots, tick, title, line, speed, arrivals):
    image, draw = film.canvas(title, line, STAMP + speed)
    for side, (name, _, _) in enumerate(SIDES):
        end = arrivals[name]
        data = shots[name][min(tick, end)]
        pos = data[0]["maze_tiles"].index("@")
        center = 30 * min(12, max(6, pos // 30)) + 9
        film.pane(image, draw, side, data, center, end, sides=SIDES)
    return image


def render(previous, ubuntu, destination):
    result = read(HERE / "results.json")
    event = result["junction"]
    assert event["landed"] and event["matched_moves"] == 475
    split = event["trip"][-1]["frame"]
    assert split == 1904 and event["matched_pictures"] > event["matched_moves"]
    games = result["games"]
    peaks = {name: games[name]["peak"] for name, _, _ in SIDES}
    arrivals = {name: games[name]["floor_13"]["frame"] for name, _, _ in SIDES}
    shots = {}
    for (name, _, _), study, folder in zip(SIDES, (PREVIOUS, HERE), (previous, ubuntu), strict=True):
        ticks = set(range(split - 16, arrivals[name] + 1, 4))
        peak = peaks[name]
        ticks.add(peak["frame"])
        shots[name] = select(study, folder, ticks)
        assert sha256(shots[name][peak["frame"]][1]).hexdigest() == peak["sha256"]
    assert shots["battery"][split][1] == shots["junction"][split][1]
    assert [shots[name][split][0]["key"] for name in shots] == ["ArrowUp", "ArrowRight"]

    destination.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1440x810", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(destination)]
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        def hold(image, frames):
            nonlocal count
            data = image.tobytes()
            for _ in range(frames):
                encoder.stdin.write(data)
            count += frames

        def show(tick, title, line, speed, frames):
            hold(compare(shots, tick, title, line, speed, arrivals), frames)

        for tick in range(split - 16, split, 4):
            show(tick, "Up. Down.", "Both players spend two units of charge getting back to where they started.", "QUARTER SPEED", 8)
        show(split, "Up again?", "Both players see the flower two steps to the right. Only one takes the turn.",
             "PAUSED", 38)
        assert event["waited_at_wall"] and event["counter"]["frame"] == 1928
        cleared = event["cleared"]["frame"]
        for tick in range(split + 4, cleared, 4):
            show(tick, "The wall buys a turn.",
                 "On the right, the player taps Down against the wall. The flower moves back within reach.",
                 "QUARTER SPEED", 8)
        show(cleared, "One flower, ten more units of charge.",
             "The nutrient count goes from 15 to 16. The earlier player has 15.",
             "PAUSED", 33)
        end = max(arrivals.values())
        for tick in range(cleared + 4, end, 4):
            show(tick, "Who reaches floor 13 first?", "The cameras stop on arrival.",
                 "REAL TIME", 2)
        lead = (arrivals["battery"] - arrivals["junction"]) / 20
        old, new = (games[key]["floor_13"] for key in shots)
        assert lead > 0 and new["nutrients"] == old["nutrients"] + 1
        show(end, f"The new player arrives {lead:.1f} seconds sooner.",
             f"It brings one more nutrient and {new['battery'] - old['battery']} extra units of charge to floor 13.",
             "FIRST ARRIVALS", 38)
        a, b = (peaks[k] for k in shots)
        assert a["floor"] == b["floor"] == 31
        assert b["nutrients"] - a["nutrients"] == 3
        title = f"{b['score'] - a['score']:+,} points in four minutes."
        line = (f"Three extra nutrients on floor 31. The current notebook scored "
                f"{games['selected']['peak']['score']:,} on this board.")
        last = max(p["frame"] for p in peaks.values())
        hold(film.overview(shots, last, peaks, "UBUNTU", freeze=True, sides=SIDES,
                           heading=(title, line, STAMP + "BEST SCORES")), 50)
    if encoder.returncode:
        raise RuntimeError("Video encoding failed")
    return dict(seconds=count / FPS, sha256=sha256(destination.read_bytes()).hexdigest(),
                cameras={k: {str(n): row["image_sha256"] for n, (row, _) in items.items()}
                         for k, items in shots.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("previous", "ubuntu", "destination"):
        cli.add_argument(name, type=Path)
    print(json.dumps(render(**vars(cli.parse_args())), indent=2))
