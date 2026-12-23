"""Measure one frozen player's scoreboard or complete decisions against the original camera."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from math import ceil
from pathlib import Path
import sys
from time import process_time_ns
from types import SimpleNamespace

from PIL import Image

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def original(directory, name):
    data = (directory / "decision-pictures" / (name + ".jpg")).read_bytes()
    if sha256(data).hexdigest() != name:
        raise ValueError(f"Changed JPEG {name}")
    return data


def panel(data):
    with Image.open(BytesIO(data)) as picture:
        if picture.size != (1600, 1000):
            raise ValueError("Unexpected organizer camera dimensions")
        return picture.crop((0, 0, 1600, 40)).convert("RGB")


def picture_fidelity(player, directory, challenger):
    from test_scoreboard_columns import reference_boxes
    if challenger:
        from mask_windows import column_boxes, native_column_boxes
        if native_column_boxes() is None:
            raise ValueError("The challenger's optional native reader is missing")
    digest = sha256()
    pictures = boxes = readable = 0
    for photo in sorted((directory / "decision-pictures").glob("*.jpg")):
        strip = panel(original(directory, photo.stem))
        mask = player.channel_mask(strip.convert("L"), player.track_threshold(99))
        expected = reference_boxes(mask)
        if challenger and column_boxes(mask) != expected:
            raise ValueError(f"Different ink bounds on {photo.name}")
        values = player.dungeon_hud(strip)
        digest.update(json.dumps([photo.stem, expected, values], separators=(",",":"), sort_keys=True).encode())
        pictures += 1
        boxes += len(expected)
        readable += bool(values)
    return dict(pictures=pictures, boxes=boxes, readable=readable, decoded_sha256=digest.hexdigest())


def run(stage, directory, mode, role):
    sys.path[:0] = [str(stage / "source"), str(stage / "kit")]
    import agent as player
    pins = read(HERE / "builds.json")[role]
    if sha256((stage / "source/agent.py").read_bytes()).hexdigest() != pins["agent"]:
        raise ValueError("Unexpected player source")
    if sha256((stage / "sdcp-contest.ipynb").read_bytes()).hexdigest() != pins["notebook"]:
        raise ValueError("Unexpected player notebook")
    if mode == "boxes":
        return picture_fidelity(player, directory, role == "trial")
    practice = read(directory / "practice.json")
    kit = read(stage / "kit/games.json")
    game = kit["games"][practice["game"]]
    width, height = kit["default_viewport"]
    with (directory / "turns.jsonl").open() as src:
        rows = [json.loads(line) for line in src]
    if [row["frame"] for row in rows] != list(range(4, round(practice["minutes"] * 60 * 20), 4)):
        raise ValueError("Incomplete decision log")
    # JPEG reads, verification, decoding the isolated score strip and packet construction
    # are all outside the timer. Whole-player time includes its own ordinary JPEG decode.
    pictures = {}
    timed = mode in ("reader", "moves")
    if timed:
        for key in dict.fromkeys(row["image_sha256"] for row in rows):
            raw = original(directory, key)
            pictures[key] = panel(raw) if mode == "reader" else raw
    values = sha256()
    times = []
    agent = player.Agent()
    for row in rows:
        key = row["image_sha256"]
        if mode == "reader":
            strip = pictures[key]
            start = process_time_ns()
            counters = player.dungeon_hud(strip)
            times.append(process_time_ns() - start)
            values.update(json.dumps(counters, sort_keys=True).encode())
            continue
        info = dict(width=width, height=height, description=game["description"], controls=game["controls"],
                    fps=row["fps"], grid_frames=row["grid_frames"],
                    remaining_s=round(practice["minutes"] * 60 - row["seconds"], 2))
        source = pictures[key] if timed else original(directory, key)
        packet = SimpleNamespace(image=source, elapsed_s=row["seconds"], frame=row["frame"],
                                 last_action=row["previous"], info=info)
        start = process_time_ns()
        reply = agent.step(packet, ())
        times.append(process_time_ns() - start)
        if (reply.tool, reply.params) != (row["tool"], row["params"]):
            raise ValueError(f"The player changed the recorded control at frame {row['frame']}")
        values.update(json.dumps([reply.tool, reply.params], sort_keys=True).encode())
    record = dict(decisions=len(rows), values_sha256=values.hexdigest())
    if timed:
        record.update(cpu_ns=sum(times), p95_cpu_ns=sorted(times)[ceil(len(times)*.95)-1], turn_ns=times)
    return record


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("camera", type=Path)
    cli.add_argument("mode", choices=("boxes", "controls", "reader", "moves"))
    cli.add_argument("role", choices=("release", "trial"))
    args = cli.parse_args()
    print(json.dumps(run(args.stage.resolve(), args.camera.resolve(), args.mode, args.role)))
