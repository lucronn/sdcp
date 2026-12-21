"""Reproduce the installed player's first different steering request across Mac and Debian."""

import argparse
import json
import sys
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(STUDY))
import playback


def log(bundle, directory):
    return list(map(json.loads, bundle.extractfile(directory + "/turns.jsonl")))


def photo(bundle, row):
    data = bundle.extractfile("pictures/" + row["image_sha256"] + ".jpg").read()
    assert (
        sha256(data).hexdigest() == row["image_sha256"]
        and len(data) == row["image_bytes"]
    )
    return data


def prior_hull(module, jpeg, positions):
    board, native_size = module.game_frame(jpeg)
    red, green, blue = board.split()
    white = module.white_pixels(red, green, blue)
    hull = ImageChops.darker(
        module.flight_mask(ImageChops.subtract(green, red), module.GREEN_HULL),
        module.flight_mask(ImageChops.subtract(green, blue), module.GREEN_OVER_BLUE),
    )
    density = ImageChops.darker(white, hull.filter(ImageFilter.BoxBlur(2)))
    # The shared native crop encloses the entire pictured ship at 3.2 seconds.
    left, top, right, bottom = 148, 432, 258, 536
    with Image.open(BytesIO(jpeg)) as frame:
        pixels = np.asarray(frame.crop((left, top, right, bottom)).convert("RGB"))
    ys, xs = np.where(pixels.min(axis=2) > 170)
    scale = native_size[0] / board.width
    return {
        "reference_crop": [left, top, right, bottom],
        "bright_native_pixels": len(xs),
        "native_center_in_board_width_units": [
            round(float(left + xs.mean()) / scale, 4),
            round(float(top + ys.mean()) / scale, 4),
        ],
        "density_at_both_measured_positions": [density.getpixel(p) for p in positions],
    }


def history(module, rows, images, previous=None):
    reader = playback.ReadFlight(module, False)
    positions = []
    for i, (row, image) in enumerate(zip(rows, images, strict=True)):
        is_last = i == len(rows) - 1
        if previous is not None and is_last:
            assert reader.actor.last_ship is not None and reader.actor.missing == 0
            reader.actor.last_ship = previous
        before = reader.actor.corner
        result = reader.read(row, image)
        if previous is None or not is_last:
            assert result["keys"] == playback.keys(row)
        if reader.actor.missing:
            positions.append(None)
        else:
            positions.append(reader.actor.last_ship)
    return {
        "positions": positions[-3:],
        "keys": result["keys"],
        "corner_before": before,
        "corner_after": reader.actor.corner,
        "shield_destination": result["destination"],
    }


def compare(mac_archive, linux_archive):
    with (
        tarfile.open(mac_archive, "r:gz") as mac,
        tarfile.open(linux_archive, "r:gz") as linux,
    ):
        dirs = ("cases/holdout-a-parent", "extended")
        bundles = (mac, linux)
        receipts = [
            json.load(bundle.extractfile(path + "/practice.json"))
            for bundle, path in zip(bundles, dirs, strict=True)
        ]
        for key in (
            "seed",
            "notebook_sha256",
            "source_sha256",
            "practice_date",
            "practice_seed_salt",
        ):
            assert receipts[0][key] == receipts[1][key]
        logs = [log(bundle, path) for bundle, path in zip(bundles, dirs, strict=True)]
        paired = list(zip(*logs))
        assert all(
            (a["frame"], a["seconds"]) == (b["frame"], b["seconds"]) for a, b in paired
        )
        first_request = next(
            i
            for i, (a, b) in enumerate(paired)
            if (a["tool"], a["params"]) != (b["tool"], b["params"])
        )
        first_move = next(
            i for i, (a, b) in enumerate(paired) if playback.keys(a) != playback.keys(b)
        )
        result = {
            "seed": receipts[0]["seed"],
            "notebook": receipts[0]["notebook_sha256"],
            "compared_turns": len(paired),
            "first_request_s": logs[0][first_request]["seconds"],
            "first_movement_s": logs[0][first_move]["seconds"],
        }
        frozen = json.loads((STUDY / "freeze.json").read_bytes())
        books = {
            "parent": STUDY.parent / "flood-input-recovery/startup/candidate.ipynb",
            "candidate": STUDY / "candidate.ipynb",
        }
        assert result["notebook"] == frozen["parent"]
        inputs = [rows[: first_move + 1] for rows in logs]
        images = [
            [photo(bundle, row) for row in rows]
            for bundle, rows in zip(bundles, inputs, strict=True)
        ]
        with playback.players(books, frozen) as modules:
            parent = modules["parent"]
            observed = [
                history(parent, rows, photos)
                for rows, photos in zip(inputs, images, strict=True)
            ]
            previous = [h["positions"][-2] for h in observed]
            assert all(point is not None for point in previous)
            assert (
                previous[0] != previous[1]
                and observed[0]["positions"][-1] == observed[1]["positions"][-1]
            )
            assert observed[0]["positions"][-3] == observed[1]["positions"][-3]
            assert all(h["shield_destination"] is None for h in observed)
            hosts = ("mac", "linux")
            result["pictures"] = {
                name: [r["image_sha256"] for r in rows[-3:]]
                for name, rows in zip(hosts, inputs, strict=True)
            }
            result["game_seconds"] = [row["seconds"] for row in inputs[0][-3:]]
            result["recorded"] = dict(zip(hosts, observed, strict=True))
            result["prior_picture_measurements"] = {
                name: prior_hull(parent, photos[-2], previous)
                for name, photos in zip(hosts, images, strict=True)
            }
            interventions = {}
            for name, rows, photos in zip(hosts, inputs, images, strict=True):
                interventions[name] = {}
                for position_name, pos in zip(hosts, previous, strict=True):
                    replay = history(parent, rows, photos, previous=pos)
                    interventions[name][position_name] = {
                        "previous": pos,
                        "keys": replay["keys"],
                        "corner": replay["corner_after"],
                    }
            result["same_picture_with_prior_position"] = interventions
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mac", type=Path)
    parser.add_argument("linux", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = compare(args.mac, args.linux)
    if args.check:
        assert json.loads(json.dumps(result)) == json.loads(args.check.read_bytes())
    print(json.dumps(result, indent=2))
