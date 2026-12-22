"""Measure the controls and visible green in the original organizer JPEGs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image


def green_samples(run, key):
    data = (run / "pictures" / (key + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == key
    with Image.open(BytesIO(data)) as photo:
        assert photo.size == (1000, 760)
        # Six-pixel inset on the original camera. Excludes the HTML and page controls.
        field = np.asarray(photo.crop((206, 86, 794, 674)).resize((147, 147), Image.Resampling.BOX),
                           dtype=np.int16)
    r, g, b = field.transpose(2, 0, 1)
    green = (g >= 65) & (g - np.maximum(r, b) >= 36)
    # A 3x3 contiguous patch eliminates isolated JPEG and resampling specks.
    connected = np.logical_and.reduce([green[i:i+145, j:j+145] for i in range(3) for j in range(3)])
    return int(connected.sum())


def review(run):
    report = json.loads((run / "practice.json").read_bytes())
    camera = json.loads((run / "pictures.json").read_bytes())
    turns = [json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()]
    game, = json.loads((run / "gga_run_details.json").read_bytes())["per_game_results"]
    assert len(camera) == len(turns) == report["steps"]
    assert not {"title", "game_id", "genre"}.intersection(camera[0]["info"])
    info = camera[0]["info"]
    expected = len(range(info["grid_frames"], round(report["minutes"]*60*info["fps"]), info["grid_frames"]))
    keys = Counter()
    delivered = {}
    for packet, turn in zip(camera, turns, strict=True):
        assert packet["frame"] == turn["frame"] and packet["image"] == turn["image_sha256"]
        for seconds, key in packet["recent"]:
            frame = round(seconds * 20)
            assert delivered.setdefault(frame, key) == key
        if turn["tool"] == "sequence":
            for step in turn["params"]["steps"]:
                keys.update(step["keys"])
        elif turn["tool"] == "press_key":
            keys[turn["params"]["key"]] += 1
    highest = (0, None, None)
    first = None
    sightings = 0
    sampled = {}
    for frame, key in sorted(delivered.items()):
        if key not in sampled:
            sampled[key] = green_samples(run, key)
        count = sampled[key]
        if count:
            sightings += 1
            if first is None:
                first = {"seconds": frame/20, "image": key}
        if count > highest[0]:
            highest = (count, frame/20, key)
    return {
        "notebook": report["notebook_sha256"], "seed": report["seed"], "game_seconds": report["game_s"],
        "opening": delivered[min(delivered)], "final_picture": camera[-1]["image"],
        "turns": len(turns), "expected_turns": expected, "missing_turns": report["decision_grid"]["unobserved_points"],
        "frames": len(delivered), "action_errors": game["action_errors"], "refused": report["refused"],
        "dropped": report["dropped"], "controls": dict(sorted(keys.items())), "raw_score": report["raw_score"],
        "green_in_frames": sightings, "first_green": first,
        "largest_green": {"interior_samples": highest[0], "seconds": highest[1], "image": highest[2]},
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = review(args.run)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("The original camera and controls reproduce the report.")
    else:
        print(json.dumps(result, indent=2))
