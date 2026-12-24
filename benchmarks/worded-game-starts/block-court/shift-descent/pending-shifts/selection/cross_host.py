"""Compare fresh Ubuntu pictures, pictured court cells and controls with the Mac runs."""

import argparse
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image

from live_linux import HERE, WORD_GAMES, Episode, read


class Pictures:
    def __init__(self, episode, layout):
        self.episode = episode
        x, y, pitch = layout["first_center_and_pitch"]
        self.xs = x + np.arange(10) * pitch
        self.ys = y + np.arange(20) * pitch
        self.empty = self.sample(episode.by_frame[min(episode.by_frame)])

    def decode(self, key):
        with Image.open(BytesIO(self.episode.images[key])) as image:
            return np.asarray(image.convert("RGB"))

    def sample(self, key):
        return self.decode(key)[self.ys[:, None], self.xs].astype(np.int16)

    @lru_cache(maxsize=256)
    def occupied(self, key):
        return np.abs(self.sample(key) - self.empty).max(axis=2) >= 80


def compare(evidence, board, role):
    identity = read(HERE.parent / "notebooks.json")[role]
    prior = HERE.parents[1] if board == "c" and role == "release" else HERE.parent
    mac = Episode(prior / f"{board}-{role}", identity, seconds=60)
    linux = Episode(
        evidence / ("ubuntu-tetris-" + board) / f"{board}-{role}", identity, seconds=60
    )
    assert mac.practice["seed"] == linux.practice["seed"]
    layout = read(WORD_GAMES / "block-court/cameras.json")[board.upper()]
    a, b = Pictures(mac, layout), Pictures(linux, layout)
    controls = jpegs = pixels = boards = 0
    for left, right in zip(mac.rows, linux.rows, strict=True):
        assert left["frame"] == right["frame"]
        controls += (left["tool"], left["params"]) == (right["tool"], right["params"])
        old, new = left["image_sha256"], right["image_sha256"]
        same_file = old == new
        jpegs += same_file
        pixels += same_file or np.array_equal(a.decode(old), b.decode(new))
        boards += np.array_equal(a.occupied(old), b.occupied(new))
    counts = {
        "seed": mac.practice["seed"],
        "decisions": len(mac.rows),
        "matching_controls": controls,
        "matching_jpegs": jpegs,
        "matching_decoded_pictures": pixels,
        "matching_occupied_grids": boards,
    }
    if board == "c" and role == "revised":
        frame = 124
        old, new = mac.by_frame[frame], linux.by_frame[frame]
        x, y, pitch = layout["first_center_and_pitch"]
        left, top = x - pitch // 2, y - pitch // 2
        delta = np.abs(a.decode(old).astype(np.int16) - b.decode(new)).max(axis=2)
        court = delta[top : top + 20 * pitch, left : left + 10 * pitch]
        counts["example"] = {
            "frame": frame,
            "mac_camera": old,
            "ubuntu_camera": new,
            "court_pixels": court.size,
            "different_court_pixels": int((court > 0).sum()),
            "court_pixels_over_8_rgb_levels": int((court > 8).sum()),
            "matching_cell_occupancies": int(
                (a.occupied(old) == b.occupied(new)).sum()
            ),
        }
    return counts


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    data = {
        b: {r: compare(args.evidence, b, r) for r in ("release", "revised")}
        for b in "cd"
    }
    if args.check:
        assert data == read(HERE / "cross-host.json")
    else:
        print(json.dumps(data, indent=2))
