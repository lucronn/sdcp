"""Show the actual commands, decision pictures and floor times on November 25."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

from trace_departure import HERE, load, read
from repeat import pictures

sys.path.insert(0, str(HERE.parent / "nearby-exit"))
import film

SIDES = (("selected", "Current SDCP", film.ORANGE), ("ubuntu", "Earlier step", film.MINT))
STAMP = "NOVEMBER 25     /     UBUNTU     /     "
FPS = 10


def sample(host, folder, report):
    rows, _, card, index, camera = load(host, folder)
    assert card == report["result"]
    requested = set(range(88, 149, 4))
    requested.update(report["summary"]["first_floor_frames"].values())
    requested.update(range(4688, 4800, 4))
    requested.add(card["peak"]["frame"])
    shots = {row["frame"]: (row, jpeg) for row, jpeg in pictures(camera, index, folder, rows)
             if row["frame"] in requested}
    assert set(shots) == requested
    return shots


def closeup(shots, tick, title, lead, labels):
    image, draw = film.canvas(title, lead, STAMP + "FLOOR 1")
    for slot, (host, name, color) in enumerate(SIDES):
        row, raw = shots[host][tick]
        x = 48 + 684 * slot
        draw.rectangle((x, 232, x + 659, 762), fill=film.INK)
        film.text(draw, x + 20, 266, name, 29, color, True)
        film.text(draw, x + 638, 266, f"{row['seconds']:.1f} s", 26, film.PAPER, anchor="rm")
        position = row["maze_tiles"].index("@")
        view = film.crop(raw, 291 if tick <= 104 else 348, position, color)
        image.paste(view.resize((660, 396), Image.Resampling.LANCZOS), (x, 300))
        label = labels[slot] if labels else (row["key"] or "Wait").removeprefix("Arrow")
        film.text(draw, x + 20, 728, label, 27, color, True, width=324)
        hud = row["hud"]
        film.text(draw, x + 638, 728, f"{hud['battery']} charge   /   {hud['nutrients']} nutrients",
                  25, film.PAPER, anchor="rm")
    return image


def scenes(shots, results):
    trial = results["trials"]["ubuntu"]
    assert trial["first_step_early"] and trial["departures"][0]["marker_visible"]
    assert results["selected"]["summary"]["waited"] == results["selected"]["summary"]["catches"] == 51
    yield closeup(shots, 92, "I waited after all 51 catches.",
                  "Both players press Down to collect the red flower. Watch the square below the robot.",
                  ("Down to collect", "Down to collect")), 32
    yield closeup(shots, 96, "The game got the first key.",
                  "The screen still looks the same. On the right, I ask to walk down one square.",
                  ("Wait", "Down to move")), 32
    yield closeup(shots, 100, "Three nutrients each.",
                  "The counter has updated. The flower is taking its time.",
                  ("Down to move", "Wait")), 26
    yield closeup(shots, 104, "One square ahead.",
                  "The player on the right has moved. The other one gets there at 5.4 seconds.",
                  ("Still waiting", "Arrived")), 28
    for tick in range(108, 149, 4):
        yield closeup(shots, tick, "Same route. Earlier start.",
                      "These are the two game cameras at the same time, slowed down.", None), 4

    reports = {"selected": results["selected"], "ubuntu": trial}
    for floor in (2, 5, 10, 15, 20, 25, 30, 31):
        entries = {host: {"frame": report["summary"]["first_floor_frames"][str(floor)]}
                   for host, report in reports.items()}
        counters = [shots[host][entry["frame"]][0]["hud"] for host, entry in entries.items()]
        assert counters[0] == counters[1] and counters[0]["floor"] == floor
        seconds = trial["seconds_ahead_at_entry"][str(floor)]
        title = f"Floor {floor}, {seconds:.1f} seconds earlier."
        line = "Both players arrive with the same charge and nutrients. Watch the clocks."
        if floor == 31:
            line = f"Both players have {counters[0]['nutrients']} nutrients. I have time to send {trial['progress']['controls']['trial'] - trial['progress']['controls']['original']} more keys."
        show = film.overview(shots, 4800, entries, "UBUNTU", sides=SIDES,
                             heading=(title, line, STAMP + "FIRST ARRIVALS"))
        yield show, 30 if floor == 31 else 19 if floor == 2 else 7

    controls = trial["progress"]["controls"]
    assert controls["common_prefix"] == controls["original"]
    for tick in range(4688, 4800, 4):
        ends = {host: {"frame": 4796} for host in reports}
        title = "The last few seconds."
        line = f"I sent the same {controls['original']} keys in order. Here’s what I did with the extra time."
        yield film.overview(shots, tick, ends, "UBUNTU", sides=SIDES,
                            heading=(title, line, STAMP + "SAME GAME CLOCK")), 2

    peaks = {host: report["result"]["peak"] for host, report in reports.items()}
    left, right = peaks["selected"], peaks["ubuntu"]
    assert (left["floor"], left["nutrients"]) == (31, 52)
    assert (right["floor"], right["nutrients"]) == (33, 52)
    title = f"{left['score']:,} to {right['score']:,} points."
    line = "Same 52 nutrients. Two extra floors. Apparently I had places to be."
    yield film.overview(shots, 4800, peaks, "UBUNTU", sides=SIDES, freeze=True,
                        heading=(title, line, STAMP + "BEST SCORES")), 40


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
    results = read(HERE / "results.json")
    shots = {host: sample(host, cache, results[host] if host == "selected" else results["trials"][host])
             for host, cache in (("selected", selected), ("ubuntu", ubuntu))}
    return encode(shots, results, destination)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for option in ("selected", "ubuntu", "destination"):
        cli.add_argument(option, type=Path)
    print(json.dumps(render(**vars(cli.parse_args())), indent=2))
