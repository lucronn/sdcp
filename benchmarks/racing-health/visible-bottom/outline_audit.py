"""Compare both racing readers on original selected-driver requests and full-size JPEGs."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import Path as CameraPath

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "stripe-followup"
sys.path[:0] = [str(PREVIOUS), str(HERE.parent / "late-departures"),
                str(HERE.parent / "pictured-car-center")]
from check_finish import ORIGINAL, camera_turns, paired_cameras, read
from diagnose import BASE, load_policy
from outline import native_center


def native_bottom(jpeg, x, y):
    """Vote on the first exterior row in original JPEG coordinates before comparing estimates."""
    # Each board pixel spans two source pixels inside the 64-pixel margins.
    cx, cy = 64 + 2 * x, 64 + 2 * y
    box = (cx - 10, cy, cx + 12, cy + 24)
    with Image.open(BytesIO(jpeg)) as image:
        if image.size != (640, 640) or min(box[:2]) < 64 or max(box[2:]) > 576:
            return None
        rgb = np.asarray(image.crop(box).convert("RGB"), dtype=np.int16)
    red, green, blue = rgb.transpose(2, 0, 1)
    # Use the native outline study's color limits, independent of the resized car masks.
    color = (blue - red > 55) | ((blue - green > 55) & (red - green > 20))
    ink = color | (rgb.max(axis=2) < 100)
    votes = Counter()
    for column in range(color.shape[1]):
        # Require at least four colored pixels terminating against four clear pixels.
        rows = np.flatnonzero(ink[:, column])
        if not len(rows):
            continue
        end = int(rows[-1]) + 1
        if 4 <= end <= len(ink) - 4 and color[end-4:end, column].all():
            votes[cy + end] += 1
    for row, count in votes.items():
        if count >= 16:
            return row
    return None


def inspect_change(jpeg, before, after):
    x, y, health = before
    counts = [round(143 * value) for value in (health, after[2])]
    assert counts[0] - counts[1] == 11
    # A 16-row square would end just before center + 8. The revised sample
    # uses the row above the original center, without moving the steering point.
    expected = 64 + 2 * (y - 1 + 8)
    edge = native_bottom(jpeg, x, y)
    # An edge one source pixel past the trial estimate is exactly halfway
    # between the two rows. Preserve the observed offsets as well as the counts.
    offset = None if edge is None else edge - expected
    verdict = {None: "unsupported", 0: "confirmed", 1: "midpoint"}.get(offset, "contradicted")
    label = native_center(jpeg, (x, y))
    return dict(position=[x, y], sample_rows=[y, y - 1], filled=counts,
                expected_exteriors=[expected + 2, expected], measured_exterior=edge, edge=verdict,
                native_center=label)


def replay(folder, selected, candidate, selected_hash):
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client

    assert read(folder / "practice.json")["notebook_sha256"] == selected_hash
    prior = selected.Agent()
    trial = candidate.Agent()
    selected_reader = selected.track_player
    comparisons = []

    def measure(ink, filled, near=None):
        # Feed both readers the exact same masks and positional hint. Only the
        # unmodified selected reading goes back into the original replay.
        before = selected_reader(ink, filled, near)
        after = candidate.track_player(ink, filled, near)
        assert (before is None) == (after is None)
        if before is not None:
            assert before[:2] == after[:2]
        comparisons.append((before, after))
        return before

    counts = Counter(requests=0, reader_calls=0, absent=0, same_position=0, shifted_up=0,
                     confirmed=0, midpoint=0, contradicted=0, unsupported=0, native_center_labeled=0,
                     native_center_matches_shift=0, changed_replies=0)
    offsets = Counter()
    changed_images = set()
    examples = {}
    serialize = partial(Client.serialize_request, None)
    with patch.object(selected, "track_player", measure):
        for turn, context, raw, tools, _ in camera_turns(folder, 2999, serialize):
            comparisons.clear()
            original = prior.step(Observation(**raw), tools)
            expected = [turn["tool"], turn["params"]]
            assert [original.tool, original.params] == expected
            result = trial.step(Observation(**raw), tools)
            actual = [result.tool, result.params]
            counts["requests"] += 1
            assert raw["frame"] == 4 * counts["requests"]
            record = dict(frame=raw["frame"], image=turn["image_sha256"], request=context["wire_sha256"])
            for before, after in comparisons:
                counts["reader_calls"] += 1
                if before is None:
                    counts["absent"] += 1
                    continue
                counts["same_position"] += 1
                if before == after:
                    continue
                change = inspect_change(raw["image"], before, after)
                counts["shifted_up"] += 1
                counts[change["edge"]] += 1
                changed_images.add(record["image"])
                if change["measured_exterior"] is not None:
                    delta = change["measured_exterior"] - change["expected_exteriors"][1]
                    offsets[delta] += 1
                if change["native_center"] is not None:
                    counts["native_center_labeled"] += 1
                    counts["native_center_matches_shift"] += change["native_center"][1] == before[1] - 1
                record["change"] = change
                examples.setdefault("first_" + change["edge"], record)
            if actual != expected:
                counts["changed_replies"] += 1
                examples.setdefault("first_changed_reply", dict(record, selected=expected, trial=actual))
    assert counts["requests"] == 2999 and counts["reader_calls"] > 0
    assert sum(offsets.values()) + counts["unsupported"] == counts["shifted_up"]
    return dict(counts=counts, exterior_offset_from_trial=dict(sorted(offsets.items())),
                distinct_changed_images=len(changed_images), **examples)


def audit(selected_path, trial_path, kit):
    sys.path[:0] = [str(selected_path), str(kit)]
    import agent

    pins = read(BASE / "package.json")
    trial_pins = read(HERE / "package.json")
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pins["agent"]
    assert sha256((trial_path / "agent.py").read_bytes()).hexdigest() == trial_pins["agent"]
    candidate = load_policy("visible_bottom_driver", trial_path)
    total = Counter()
    cases = {}
    for name in ("crash", "repeat", "a", "b", "c", "d"):
        results = ORIGINAL if name == "crash" else PREVIOUS / "results"
        metadata = read(results / name / "off_line-archive.json")
        with paired_cameras(metadata) as archive:
            folder = CameraPath(archive, at="selected/off_line/")
            report = replay(folder, agent, candidate, pins["notebook"])
        total.update(report["counts"])
        cases[name] = dict(archive=metadata["sha256"], **report)
        print(name, dict(report["counts"]), file=sys.stderr, flush=True)
    return dict(selected=pins["notebook"], trial=trial_pins["notebook"], total=total, cases=cases)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("selected", "trial", "kit"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    result = audit(args.selected.resolve(), args.trial.resolve(), args.kit.resolve())
    print(json.dumps(result, indent=2))
