"""Measure alignment on the pinned reverse-trial camera, outside the player.

Put the 387110f6 notebook's modules on PYTHONPATH. Run edges.py RECORDING OUTPUT.json.
The only file written is a new report. Distances and offsets use thumbnail pixels.
"""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, __version__ as pillow_version

import agent


RESULT = "892a8cd10dacedc82b2f8fb3eafccc99c8a82e2904f66775a8b9fb115c12981a"
READER = "54d4eb20ce6af22c3119bac7f2aba5a3410275f2423d478adeab9affb108cf3d"
SIDES = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1)}
MIN_CONTRAST = 9
MIN_LANES = 3
TOLERANCE = 2
RADIUS = 5


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Digest mismatch for {path}")
    return data


def read_camera(recording):
    result = json.loads(verified(recording / "result.json", RESULT))
    game = recording / "numbers/game"
    evidence = result["original_measure"]["evidence"]
    files = {name: verified(game / name, digest) for name, digest in evidence.items()}
    pictures = json.loads(files["pictures.json"])
    turns = files["turns.jsonl"]
    rows = {row["frame"]: row for row in map(json.loads, turns.splitlines())}
    frames = {}
    for packet in pictures:
        for t, key in packet["recent"]:
            number = len(frames) + 1
            if t != number / 20:
                raise ValueError(f"Camera discontinuity at frame {number}")
            frames[number] = key
        f = packet["frame"]
        if f != len(frames) or not frames[f] == packet["image"] == rows[f]["image_sha256"]:
            raise ValueError(f"Wrong decision frame {f}")
    moves = {}
    for attempt in result["attempts"]:
        if attempt["outcome"] != "verified":
            continue
        f = attempt["applied"]
        receipt = rows[f]["previous"]
        if not (f == attempt["frame"] + 4 and receipt["frame"] == f and receipt["ok"]
                and receipt["tool"] == "press_key" and rows[f - 4]["key"] == attempt["key"]
                and rows[f]["tool"] == "skip" and rows[f + 4]["previous"]["tool"] == "skip"
                and rows[f + 4]["previous"]["ok"]):
            raise ValueError(f"Missing key or skip receipt for application frame {f}")
        moves[f] = attempt["key"]
    if len(frames) != 596 or len(rows) != 149 or len(moves) != result["summary"]["verified"]:
        raise ValueError("Incomplete camera or move inventory")
    return game, frames, moves, pictures[0]["info"], evidence


def sample(image, geometry):
    """Scan each outermost face outwards through its expected boundary."""
    x, y, dx, dy, size = geometry
    pixels = image.load()
    distance = agent.tile_color_distance
    sides = {}
    for side, (ux, uy) in SIDES.items():
        lanes = []
        for lane in range(4):
            col = lane if ux == 0 else max(0, 3 * ux)
            row = lane if uy == 0 else max(0, 3 * uy)
            a, b = x + col * dx, y + row * dy
            face = pixels[round(a + ux * size * .45), round(b + uy * size * .45)]
            gutter = pixels[round(a + ux * dx / 2), round(b + uy * dy / 2)]
            ax, ay = round(a + ux * size / 2), round(b + uy * size / 2)
            contrast = distance(face, gutter)
            offset = None
            if contrast >= MIN_CONTRAST:
                for step in range(-RADIUS, RADIUS + 1):
                    color = pixels[ax + step * ux, ay + step * uy]
                    if distance(color, gutter) < distance(color, face):
                        offset = step
                        break
            lanes.append((contrast, offset))
        sides[side] = lanes
    return sides


def compare(reference, current, inventory):
    counts = {}
    for side, lanes in current.items():
        stats = inventory[side]
        accepted = 0
        for (_, old), (contrast, now) in zip(reference[side], lanes, strict=True):
            stats["contrast"][contrast] += 1
            stats["offset"]["unresolved" if now is None else now] += 1
            if old is not None and now is not None:
                stats["change"][now - old] += 1
                accepted += abs(now - old) <= TOLERANCE
        stats["accepted_lanes"][accepted] += 1
        counts[side] = accepted
    return counts


def inventory():
    return {side: {key: Counter() for key in ("contrast", "offset", "change", "accepted_lanes")}
            for side in SIDES}


def zoom(jpeg, scale, center):
    """Resample at original resolution about the observed board center, then re-encode."""
    with Image.open(BytesIO(jpeg)) as image:
        x, y = center[0] * image.width, center[1] * image.height
        k = 1 / scale
        transform = (k, 0, x * (1 - k), 0, k, y * (1 - k))
        scaled = image.transform(image.size, Image.Transform.AFFINE, transform, Image.Resampling.BILINEAR)
        buffer = BytesIO()
        scaled.save(buffer, "JPEG", quality=90)
        return buffer.getvalue()


def measure(recording):
    verified(Path(agent.__file__), READER)
    game, frames, moves, info, evidence = read_camera(recording)
    keys = agent.sliding_keys(info["controls"].lower(), info["description"].lower())
    opening = verified(game / "pictures" / (frames[4] + ".jpg"), frames[4])
    image = agent.game_thumbnail(opening, 512)
    geometry = agent.sliding_geometry(image)
    x, y, dx, dy, _ = geometry
    center = ((x + 1.5 * dx) / image.width, (y + 1.5 * dy) / image.height)
    original = sample(image, geometry)
    stats, motion = inventory(), inventory()
    failures, motion_failures = [], []
    windows = {}
    variants = {scale: {"tested": 0, "accepted": 0, "unexpected": [], "sides": inventory()}
                for scale in (.98, 1., 1.02)}
    digests = {scale: sha256() for scale in variants}
    active = None
    for f, key in frames.items():
        jpeg = verified(game / "pictures" / (key + ".jpg"), key)
        image = agent.game_thumbnail(jpeg, 512)
        current = sample(image, geometry)
        counts = compare(original, current, stats)
        if min(counts.values()) < MIN_LANES:
            failures.append({"frame": f, "jpeg": key, "accepted_lanes": counts, "samples": current})
        if f in moves:
            # The applied key has not moved the tiles yet. Derive the crossing probes
            # from the photographed board, independently of the saved referee's ranks.
            board = agent.sliding_board(image, geometry)
            if board is None:
                raise ValueError(f"Unreadable application board at frame {f}")
            crossings = agent.slide_crossings(image, geometry, board, keys.index(moves[f]))
            reference = current
            active = f
            windows[f] = []
        if active is None or not active < f <= active + 4:
            continue
        counts = compare(reference, current, motion)
        if min(counts.values()) < MIN_LANES:
            motion_failures.append({"frame": f, "jpeg": key, "accepted_lanes": counts})
        if any(all(agent.tile_color_distance(image.getpixel(p), color) <= 10 for p, color in group)
               for group in crossings):
            windows[active].append(f)
        for scale, trial in variants.items():
            encoded = zoom(jpeg, scale, center)
            digests[scale].update(sha256(encoded).digest())
            scaled = agent.game_thumbnail(encoded, 512)
            counts = compare(reference, sample(scaled, geometry), trial["sides"])
            accepted = min(counts.values()) >= MIN_LANES
            trial["tested"] += 1
            trial["accepted"] += accepted
            if accepted != (scale == 1):
                trial["unexpected"].append({"frame": f, "accepted_lanes": counts})
    window_frames = len(windows) * 4
    for scale, trial in variants.items():
        if trial["tested"] != window_frames:
            raise ValueError("Incomplete four-frame motion window")
        trial["rejected"] = trial["tested"] - trial["accepted"]
        trial["jpeg_digest_sequence_sha256"] = digests[scale].hexdigest()
    return {
        "source": {"result_sha256": RESULT, "camera": evidence, "agent_sha256": READER,
                   "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                   "python": sys.version.split()[0], "pillow": pillow_version},
        "parameters": {"thumbnail": image.size, "geometry": geometry, "minimum_contrast": MIN_CONTRAST,
                       "minimum_lanes": MIN_LANES, "offset_tolerance": TOLERANCE, "scan_radius": RADIUS,
                       "reference_contrast_offset": original},
        "camera": {"frames": len(frames), "accepted": len(frames) - len(failures),
                   "rejected_decisions": [item["frame"] for item in failures if item["frame"] % 4 == 0],
                   "failures": failures, "sides": stats},
        "motion": {"verified_moves": len(moves), "frames": window_frames,
                   "accepted": window_frames - len(motion_failures), "failures": motion_failures,
                   "crossing_frames": sum(map(len, windows.values())),
                   "crossings_by_application": windows, "sides": motion},
        "bilinear_jpeg_quality_90": variants,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = measure(args.recording)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(json.dumps({"camera": report["camera"]["accepted"], "motion": report["motion"]["accepted"],
                      "crossings": report["motion"]["crossing_frames"],
                      "zoom_accepted": {k: v["accepted"] for k, v in report["bilinear_jpeg_quality_90"].items()}}))
