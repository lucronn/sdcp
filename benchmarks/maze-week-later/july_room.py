"""Read the July players' first floor-22 arrival and follow it to depletion."""
import gzip
from hashlib import sha256
import json
from pathlib import Path

from check import action, read_picture
from maze_pixels import walking_distances

HERE = Path(__file__).resolve().parent


def first_arrival(folder):
    with gzip.open(folder / "run.json.gz") as source:
        run = json.load(source)
    attempt = run["attempts"][0]
    peak, end = attempt["peak"], attempt["depletion"]
    rows = {r["frame"]: r for r in run["turns"]}
    digest = peak["sha256"]
    photo = folder / "pictures" / (digest + ".jpg")
    assert sha256(photo.read_bytes()).hexdigest() == rows[peak["frame"]]["image_sha256"] == digest
    board, hud = read_picture(photo)
    assert board == rows[peak["frame"]]["maze_tiles"]
    assert hud == rows[peak["frame"]]["hud"] and rows[peak["frame"]-4]["hud"]["floor"] == hud["floor"]-1
    trace = [rows[f] for f in range(peak["frame"], end["frame"]+1, 4)]
    assert all(r["hud"]["floor"] == hud["floor"] and r["hud"]["nutrients"] == hud["nutrients"] for r in trace)
    assert end["battery"] == trace[-1]["hud"]["battery"] == 0
    charge = []
    for r in trace:
        reading = r["hud"]["battery"]
        if not charge or reading != charge[-1]:
            charge.append(reading)
    return {
        "first_frame": peak["frame"], "last_frame": end["frame"], "picture": digest,
        "displayed": hud, "walking_steps_in_first_picture": walking_distances(board),
        "charge_readings": charge, "elapsed_game_seconds": (end["frame"]-peak["frame"])/20,
        "arrows": [action(r)[1]["key"] for r in trace if action(r)[1].get("key", "").startswith("Arrow")],
    }


if __name__ == "__main__":
    readings = [first_arrival(HERE / f"2026-07-30-{role}") for role in ("selected", "trial")]
    assert readings[0] == readings[1]
    print(json.dumps(readings[0], indent=2))
