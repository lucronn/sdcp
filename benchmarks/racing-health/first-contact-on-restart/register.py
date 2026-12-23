"""Recover both registered keys from their delivered programs and original pictures."""

import json
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from experiment import HERE, SEED, read

REQUESTS = {
    "first": (
        1,
        44,
        "0dc1bb0fc1bb85a79a0dd4c9f75aaadf5d24d8dcaa30b77452e9ac779f17680b",
    ),
    "fifth": (
        5,
        1260,
        "b7f7ca4efc502fde348aeaaf4f336c3de0becb4ee3c374db907429a5b2e727ea",
    ),
}


def choices(race):
    receipt = read(race / "practice.json")
    assert receipt["practice_racing_layout"]["seed"] == SEED

    def rows(filename):
        return {
            r["frame"]: r
            for r in map(json.loads, (race / filename).read_bytes().splitlines())
        }

    turns, packets = rows("turns.jsonl"), rows("packets.jsonl")
    assert set(turns) == set(packets) == set(range(4, 2400, 4))
    result = {}
    for case, (life, frame, picture) in REQUESTS.items():
        turn = turns[frame]
        raw = (race / "pictures" / (picture + ".jpg")).read_bytes()
        assert (
            sha256(raw).hexdigest()
            == turn["image_sha256"]
            == packets[frame]["image"]
            == picture
        )
        next_packet = packets[frame + 4]
        assert next_packet["last_action"]["ok"]
        accepted = [
            next(
                (
                    s["keys"]
                    for s in next_packet["program"]
                    if s["start_frame"] <= t < s["end_frame"]
                ),
                [],
            )
            for t in range(frame + 4, frame + 8)
        ]
        assert accepted == [[], [], [], ["ArrowRight"]]
        initial = [turn["tool"], turn["params"]]
        assert initial == [
            "sequence",
            {
                "steps": [
                    {"keys": [], "duration_frames": 3},
                    {"keys": ["ArrowRight"], "duration_frames": 1},
                    {"keys": [], "duration_frames": 0},
                ]
            },
        ]
        result[case] = {
            "life": life,
            "frame": frame,
            "image": picture,
            "initial": initial,
            "replacement": [
                "sequence",
                {"steps": [{"keys": [], "duration_frames": 0}]},
            ],
            "original_keys": accepted,
            "replacement_keys": [[], [], [], []],
            "effect": frame + 8,
        }
    # The second registration uses the existing camera projection and leaves the first comparison intact.
    for case in ("first", "fifth"):
        opening = read(HERE / "clearance.json")[case][-1]
        original = result[case]
        assert (
            opening["frame"] == original["frame"]
            and opening["image"] == original["image"]
        )
        full = opening["routes"]["free_after_queue"]
        assert full["clear_ticks"] == 20 and full["path"][4:8] == [0, 1, 1, 1]
        prefix = [[], ["ArrowLeft"], ["ArrowLeft"], ["ArrowLeft"]]
        result["escape-" + case] = {
            **original,
            "replacement": [
                "sequence",
                {
                    "steps": [
                        {"keys": [], "duration_frames": 1},
                        {"keys": ["ArrowLeft"], "duration_frames": 3},
                        {"keys": [], "duration_frames": 0},
                    ]
                },
            ],
            "replacement_keys": prefix,
            "effect": original["frame"] + 6,
        }
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    data = choices(args.original)
    if args.check:
        assert data == read(HERE / "choices.json")
    else:
        (HERE / "choices.json").write_text(json.dumps(data, indent=2) + "\n")
