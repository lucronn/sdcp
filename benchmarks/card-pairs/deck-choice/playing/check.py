"""Recheck the original card pictures, input receipts and comparisons across games."""

import argparse
import gzip
import json
import re
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from pictured_matches import (
    CENTERS,
    centered_face,
    native_point,
    printed_icons,
    score,
    vacant,
)

HERE = Path(__file__).resolve().parent
CARDS = HERE.parents[1]
sys.path.insert(0, str(CARDS))
from verify import circuit, game, read

sys.path.insert(0, str(CARDS.parent / "animated-number-merge/early-turns"))
from check_archive import inspect


def pictured(
    folder, measurement, observations, native_faces=False, center_native=False, *, icons=printed_icons
):
    with gzip.open(folder / "pictures.json.gz", "rt") as stream:
        packets = json.load(stream)
    index = {
        round(t * 20): key
        for p in packets
        for t, key in [*p["recent"], (p["seconds"], p["image"])]
    }
    assert set(index) == set(range(1, 1197))
    originals = measurement["originals"]

    def photo(frame):
        key = originals[str(frame)]
        path = folder / "witness" / f"{frame}.jpg"
        assert index[frame] == key == sha256(path.read_bytes()).hexdigest()
        with Image.open(path) as picture:
            return picture.convert("RGB")

    clicks = observations["clicks"]
    assert all(row["acknowledged"] for row in clicks)
    assert clicks[0]["seconds"] == measurement["menu_requested_at_s"]
    assert len(clicks) == measurement["board_clicks"] + 1
    assert (
        sha256((folder / "opening.jpg").read_bytes()).hexdigest()
        == index[clicks[0]["frame"]]
    )
    size = packets[0]["info"]["width"], packets[0]["info"]["height"]
    assert photo(clicks[0]["frame"]).size == size
    board = photo(round(measurement["first_board_s"] * 20))
    with Image.open(HERE / "opening-only/finish.jpg") as reference:
        back = centered_face(reference, 1)
    assert (
        sum(
            np.abs(centered_face(board, i) - back).mean() < 10
            for i in range(len(CENTERS))
        )
        >= 5
    )
    positions = {row["frame"]: row["point"] for row in clicks}
    finished = set()
    for pair in measurement["matches"]:
        a, b = pair["cells"]
        assert a != b and not ({a, b} & finished)
        first, second = pair["click_frames"]
        exposed, cleared = pair["both_faces"], pair["both_vacant"]
        assert first < second < exposed < cleared and pair["seconds"] == cleared / 20
        for cell, frame in ((a, first), (b, second)):
            assert (
                max(
                    abs(x - y)
                    for x, y in zip(
                        native_point(*CENTERS[cell], size),
                        positions[frame],
                        strict=True,
                    )
                )
                < 10
            )
        for frame in (exposed, exposed + 1):
            view = photo(frame)
            assert icons(
                centered_face(view, a, native_faces),
                centered_face(view, b, native_faces),
                center_native,
            )
        for frame in (cleared, cleared + 1):
            view = photo(frame)
            assert vacant(centered_face(view, a)) and vacant(centered_face(view, b))
        finished.update((a, b))
    assert len(finished) == 2 * measurement["pictured_pairs"]


def report(archives):
    identity = read(HERE / "identity.json")
    cases = identity["attempts"] | {
        name: identity["candidate"] for name in ("deck-known-final", "deck-fresh-final")
    }
    games = {}
    for name, notebook in cases.items():
        folder = HERE / name
        run = game(name, {"layout": None, "visible_pairs": []}, notebook, HERE)
        observations = read(folder / "observations.json")
        measurement = read(folder / "matches.json")
        expected_salt = (
            "covered-pairs-deck-f"
            if name == "deck-fresh-final"
            else "covered-pairs-deck-e"
        )
        assert observations["salt"] == expected_salt
        pictured(folder, measurement, observations)
        if archives:
            archive = archives / observations["original"]["archive"]
            assert inspect(folder, archive) == observations["original"]
            assert score(archive) == measurement
        games[name] = {
            "notebook": notebook,
            "seed": run["seed"],
            "replies": run["replies"],
            "exact_replay": read(folder / "replay.json")["matching_prefix"],
            "clean_clock": run["clean_clock"],
            "controls": observations["controls"],
            "first_board_s": measurement["first_board_s"],
            "pairs": measurement["pictured_pairs"],
            "pair_times_s": [pair["seconds"] for pair in measurement["matches"]],
        }
    previous = read(HERE.parent / "results.json")["games"]
    known, fresh = games["deck-known-final"], games["deck-fresh-final"]
    assert all(
        r["seed"] == known["seed"] for k, r in games.items() if k != "deck-fresh-final"
    )
    assert known["seed"] == previous["deck-repair"]["seed"] != fresh["seed"]
    earlier = read(HERE / "previous-cards.json")
    for name, outcome in earlier.items():
        assert (
            outcome["original"]
            == read(CARDS / "rejections" / name / "observations.json")["original"][
                "sha256"
            ]
        )
    assert set(earlier) == {"fresh-fruit-repair", "fresh-emoji-repair"}
    public = circuit(identity, HERE)
    suite = (HERE / "source-tests.txt").read_text()
    count = int(re.search(r"Ran (\d+) tests", suite)[1])
    criteria = {
        "both_boards_complete": known["pairs"] == fresh["pairs"] == 5,
        "all_clocks_and_replays": all(
            r["clean_clock"] and r["exact_replay"] == r["replies"] == 299
            for r in games.values()
        ),
        "both_prior_card_replays": all(
            r["first_change"] is None and r["matching_prefix"] == 299
            for r in earlier.values()
        ),
        "four_public_games": all(
            r["clean"]
            and r["all_turns"]
            and r["same_pictures"] == r["same_controls"] == 149
            for r in public.values()
        ),
        "source_tests": suite.rstrip().endswith("OK") and count >= 436,
    }
    return {
        "previous_pairs": {k: v["pictured_pairs"] for k, v in previous.items()},
        "games": games,
        "previous_cards": earlier,
        "public_games": public,
        "source_tests": count,
        "criteria": criteria,
        "qualified_for_separate_selection": all(criteria.values()),
        "installed_at_registration": identity["baseline"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = report(args.archives)
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
