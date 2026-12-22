"""Score the independent Frogger recordings from their original rendered pixels."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image


def decode(data):
    with Image.open(BytesIO(data)) as image:
        if image.size != (920, 760):
            raise ValueError(f"Unexpected camera dimensions {image.size}")
        raw = np.asarray(image.convert("RGB"))
    white_letters = np.all(raw[11:45, 344:523] > 225, axis=2)
    red, green, blue = raw[::2, ::2].transpose(2, 0, 1)
    frog = (green > 142) & (red < 65) & (blue < 70)
    return frog, np.count_nonzero(white_letters) > 250


def groups(coords):
    occupied = np.unique(coords)
    return np.split(occupied, np.flatnonzero(np.diff(occupied) > 3) + 1)


def marks(mask):
    y, x = np.nonzero(mask[5:303, 5:429])
    if not len(y):
        return
    y += 5
    x += 5
    for band in groups(y):
        inside = (y >= band[0]) & (y <= band[-1])
        for span in groups(x[inside]):
            selected = inside & (x >= span[0]) & (x <= span[-1])
            area = np.count_nonzero(selected)
            if not (45 <= area <= 150 and 6 <= np.ptp(span) <= 22):
                continue
            cx = round(float(x[selected].mean()))
            cy = round(float(y[selected].mean()))
            if cx < 11 or cy < 11:
                continue
            sample = mask[cy-11:cy+12, cx-11:cx+12]
            if sample.shape == (23, 23):
                yield 2 * cx, 2 * cy, sample


def templates(first_camera):
    mask, _ = decode(first_camera)
    initial = [sample for _, y, sample in marks(mask) if abs(y-584) <= 6]
    if len(initial) != 1:
        raise ValueError("The starting frog is ambiguous in the opening picture")
    return np.stack([np.roll(np.rot90(initial[0], k), (dy, dx), (0, 1))
                     for k in range(4) for dy in (-1, 0, 1) for dx in (-1, 0, 1)])


def locate(mask, shapes):
    found = []
    for x, y, sample in marks(mask):
        overlap = np.count_nonzero(shapes & sample, axis=(1, 2))
        union = np.count_nonzero(shapes | sample, axis=(1, 2))
        if (overlap / union).max() >= 0.67:
            found.append((x, y))
    return found[0] if len(found) == 1 else None


def score(root, identity, turning=None):
    practice = json.loads((root / "practice.json").read_bytes())
    result, = json.loads((root / "gga_run_details.json").read_bytes())["per_game_results"]
    packets = json.loads((root / "pictures.json").read_bytes())
    turns = [json.loads(line) for line in (root / "turns.jsonl").read_bytes().splitlines()]
    assert practice["notebook_sha256"] == identity and practice["seed"] == result["seed"]
    assert not {"title", "game_id", "genre"} & packets[0]["info"].keys()
    photos = {}
    acknowledgments = 0
    for i, (packet, turn) in enumerate(zip(packets, turns, strict=True)):
        assert packet["image"] == turn["image_sha256"] and packet["frame"] == turn["frame"]
        if i and turn["previous"].get("ok") and turn["previous"]["tool"] == turns[i-1]["tool"]:
            acknowledgments += 1
        for seconds, digest in packet["recent"]:
            tick = round(seconds * 20)
            assert tick not in photos
            photos[tick] = digest

    def jpeg(digest):
        content = (root / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(content).hexdigest() == digest
        return content

    shapes = templates(jpeg(photos[min(photos)]))
    if turning is not None:
        # The released camera shows the frog halfway through a turn on the bank.
        # Match turns in either direction without treating a second shape as a frog.
        turns_on_bank = templates(turning)
        shapes = np.concatenate([shapes, turns_on_bank, turns_on_bank[:, :, ::-1]])
    observations = {}
    for digest in set(photos.values()):
        mask, banner = decode(jpeg(digest))
        observations[digest] = locate(mask, shapes), banner

    game_over = next((tick for tick in sorted(photos) if tick+1 in photos
                      and observations[photos[tick]][1] and observations[photos[tick+1]][1]), None)
    maximum = -1
    advances = []
    middles = []
    bridges = []
    previous = None
    previous_tick = None
    last_bank = None
    connected = False
    unread = 0
    for tick, digest in sorted(photos.items()):
        if game_over is not None and tick >= game_over:
            break
        position = observations[digest][0]
        if position is None:
            previous = None
            connected = False
            unread += 1
            continue
        x, y = position
        if (previous_tick != tick-1 or previous is None or
                max(abs(x-previous[0]), abs(y-previous[1])) > 26):
            connected = False
        previous, previous_tick = position, tick
        row = round((584 - y) / 50)
        if not 0 <= row < 12 or abs(584 - 50*row - y) > 6:
            continue
        if row == 0:
            connected = True
            last_bank = 0
        if connected:
            proof = dict(row=row, frame=tick, seconds=tick/20, x=x, y=y, jpeg=digest)
            if row > maximum:
                maximum = row
                advances.append(proof)
            if row == 5 and last_bank == 0:
                middles.append(proof)
                last_bank = 5
            if row == 11 and last_bank == 5:
                bridges.append(proof)
                connected = False

    return dict(notebook=identity, seed=practice["seed"], opening=photos[min(photos)],
                delivered=len(photos), turns=len(turns), drawn=result["picture_stats"]["drawn"],
                acknowledgments=acknowledgments, refused=practice["refused"],
                dropped=practice["dropped"], callback_errors=practice["agent_errors"],
                tools=dict(Counter(t["tool"] for t in turns)), unreadable_before_end=unread,
                game_over_seconds=None if game_over is None else game_over/20,
                game_over_jpeg=None if game_over is None else photos[game_over],
                maximum_confirmed_row=maximum, first_of_each_new_row=advances,
                middle_bank_arrivals=middles, bridge_arrivals=bridges)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("notebook")
    cli.add_argument("--turning", type=Path, help="Original starting-bank photo of a frog turning")
    args = cli.parse_args()
    turning = args.turning.read_bytes() if args.turning else None
    print(json.dumps(score(args.root, args.notebook, turning), indent=2))
