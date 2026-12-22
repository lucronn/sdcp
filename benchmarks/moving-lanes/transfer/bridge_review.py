"""Check a continuous path to an occupied bridge bay and a newly spawned starting frog."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transfer_score import decode, marks, templates


def scores(shapes, sample):
    overlap = np.count_nonzero(shapes & sample, axis=(1, 2))
    union = np.count_nonzero(shapes | sample, axis=(1, 2))
    return float((overlap / union).max())


def all_angles(first):
    mask, _ = decode(first)
    (source,) = [s for _, y, s in marks(mask) if abs(y - 584) <= 6]
    outline = Image.fromarray(source.astype(np.uint8) * 255)
    rotations = []
    for angle in range(0, 360, 10):
        turned = (
            np.asarray(outline.rotate(angle, resample=Image.Resampling.BILINEAR)) > 110
        )
        for shape in (turned, turned[:, ::-1]):
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    rotations.append(np.roll(shape, (dy, dx), (0, 1)))
    return np.stack(rotations)


def review(root, *, follow_respawns=False, winning_landing=None):
    packets = json.loads((root / "pictures.json").read_bytes())
    frames = {round(t * 20): k for p in packets for t, k in p["recent"]}
    assert len(frames) == sum(len(p["recent"]) for p in packets)

    def photo(digest):
        data = (root / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == digest
        return data

    initial = photo(frames[min(frames)])
    diagonal = templates(
        Path(__file__).with_name("turning-on-the-bank.jpg").read_bytes()
    )
    primary = np.concatenate([templates(initial), diagonal, diagonal[:, :, ::-1]])
    rotated = all_angles(initial)
    trajectory = []
    crossings = []
    respawns = []
    furthest = 0
    prior_tick = None
    for tick, digest in sorted(frames.items()):
        if prior_tick != tick - 1:
            trajectory = []
        prior_tick = tick
        mask, terminal = decode(photo(digest))
        finish = winning_landing if terminal and winning_landing and tick == winning_landing[0] else None
        if terminal and finish is None:
            break
        pieces = []
        for x, y, sample in marks(mask):
            strength = scores(primary, sample)
            method = "bank photographs"
            if strength < 0.67:
                strength = scores(rotated, sample)
                method = "rotated opening silhouette"
                if strength < 0.70:
                    continue
            pieces.append((x, y, method, round(strength, 3)))
        follows = []
        if trajectory:
            old = trajectory[-1]
            follows = [
                v
                for v in pieces
                if max(abs(v[0] - old["x"]), abs(v[1] - old["y"])) <= 26
            ]
        if len(follows) != 1:
            trajectory = []
            follows = [v for v in pieces if abs(v[1] - 584) <= 6]
            if len(follows) != 1:
                continue
        x, y, method, strength = follows[0]
        row = round((584 - y) / 50)
        landed = row if 0 <= row <= 11 and abs(584 - 50 * row - y) <= 6 else None
        proof = dict(
            frame=tick,
            x=x,
            y=y,
            row=landed,
            match=method,
            overlap=strength,
            jpeg=digest,
        )
        if landed == 0:
            trajectory = []
        trajectory.append(proof)
        if landed is not None:
            furthest = max(furthest, landed)
            if follow_respawns and respawns and landed > respawns[-1]["furthest_row"]:
                respawns[-1]["furthest_row"] = landed
                respawns[-1]["first_at_each_row"].append(proof)
        if landed != 11 or len(trajectory) < 2 or trajectory[-2]["row"] != 11:
            continue
        starts = [v for v in pieces if abs(v[1] - 584) <= 6]
        if finish is not None:
            if not finish[1] <= x < finish[2]:
                break
        elif len(starts) != 1:
            continue
        if {s["row"] for s in trajectory if s["row"] is not None} != set(range(12)):
            continue
        assert all(
            b["frame"] == a["frame"] + 1 for a, b in zip(trajectory, trajectory[1:])
        )
        assert all(
            max(abs(b["x"] - a["x"]), abs(b["y"] - a["y"])) <= 26
            for a, b in zip(trajectory, trajectory[1:])
        )
        crossings.append(
            dict(
                landing=trajectory[-2]["frame"] / 20,
                confirmed=tick / 20,
                new_frog=None if finish is not None else list(starts[0][:2]),
                trajectory=trajectory,
            )
        )
        if finish is not None:
            break
        # The parked sprite is now distinct from the next frog at the starting bank.
        x, y, method, strength = starts[0]
        if follow_respawns:
            respawns.append(
                {"spawn_frame": tick, "furthest_row": 0, "first_at_each_row": []}
            )
        trajectory = [
            dict(
                frame=tick, x=x, y=y, row=0, match=method, overlap=strength, jpeg=digest
            )
        ]
    result = dict(
        notebook=json.loads((root / "practice.json").read_bytes())["notebook_sha256"],
        furthest_continuous_row=furthest,
        crossings=crossings,
    )
    if follow_respawns:
        result["respawns"] = respawns
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = review(args.game)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("Reproduced the original path and the bridge occupancy check.")
    else:
        print(json.dumps(result, indent=2))
