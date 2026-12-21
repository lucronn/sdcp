"""Check the independent smaller-board selection from both players' original receipts."""

import argparse
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image

from evidence import audit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check import game, inspect, pictured, read, report
from pictured_matches import score


def compare(archives=None):
    registered = read(HERE / "parameters.json")
    development = report(archives)
    assert development == read(HERE.parent / "results.json")
    identity = read(HERE.parent / "identity.json")
    games = {}
    for name, role in (
        ("smaller-installed", "baseline"),
        ("smaller-candidate", "candidate"),
    ):
        folder = HERE / name
        run = game(name, {"layout": None, "visible_pairs": []}, identity[role], HERE)
        observations = read(folder / "observations.json")
        assert observations["salt"] == registered["seed_salt"]
        with Image.open(folder / "opening.jpg") as view:
            assert list(view.size) == registered["viewport"]
        if archives:
            archive = archives / observations["original"]["archive"]
            assert inspect(folder, archive) == observations["original"]
        if run["clicks"]:
            measurement = read(folder / "matches.json")
            pictured(
                folder, measurement, observations, native_faces=True, center_native=True
            )
            if measurement["pictured_pairs"] == 5:
                assert audit(folder, measurement) == read(HERE / "picture-audit.json")
            thumbnail = read(folder / "thumbnail-matches.json")
            native = read(folder / "native-matches.json")
            if archives:
                assert (
                    score(archive, native_faces=True, center_native=True) == measurement
                )
                assert score(archive, native_faces=True) == native
                assert score(archive) == thumbnail
            pairs = measurement["pictured_pairs"]
            times = [m["seconds"] for m in measurement["matches"]]
        else:
            assert (
                observations["controls"] == {"skip": run["replies"]}
                and run["distinct_pictures"] == 1
            )
            with gzip.open(folder / "pictures.json.gz", "rt") as file:
                packets = json.load(file)
            samples = {
                round(t * 20)
                for p in packets
                for t, k in [*p["recent"], (p["seconds"], p["image"])]
                if k == run["opening"]
            }
            assert (
                samples == set(range(1, 1197))
                and run["opening"] == observations["finish"]
            )
            pairs, times = 0, []
            thumbnail = {"pictured_pairs": 0}
            native = {"pictured_pairs": 0}
        games[name] = {
            "notebook": identity[role],
            "seed": run["seed"],
            "opening": run["opening"],
            "pairs": pairs,
            "thumbnail_pairs": thumbnail["pictured_pairs"],
            "native_fixed_center_pairs": native["pictured_pairs"],
            "pair_times_s": times,
            "controls": observations["controls"],
            "replies": run["replies"],
            "clean_clock": run["clean_clock"],
            "matching_replay": read(folder / "replay.json")["matching_prefix"],
        }
    control, trial = games.values()
    assert control["seed"] == trial["seed"] and control["opening"] == trial["opening"]
    assert trial["seed"] not in {run["seed"] for run in development["games"].values()}
    criteria = {
        "development_qualified": development["qualified_for_separate_selection"],
        "five_pairs": trial["pairs"] == 5,
        "more_pairs_than_installed": trial["pairs"] > control["pairs"],
        "both_clocks": all(r["clean_clock"] for r in games.values()),
        "both_replays": all(
            r["replies"] == r["matching_replay"] == 299 for r in games.values()
        ),
    }
    return {
        "viewport": registered["viewport"],
        "registration": registered["registration"],
        "games": games,
        "criteria": criteria,
        "selected": identity["candidate"]
        if all(criteria.values())
        else identity["baseline"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = compare(args.archives)
    if args.check:
        assert result == read(HERE / "comparison.json")
        proof = read(HERE / "selection.json")
        assert proof["selected"] == proof["active_source_rebuild"] == result["selected"]
        assert proof["criterion_result"] == result["criteria"]
        for name, field in (
            (HERE / "comparison.json", "comparison_sha256"),
            (HERE.parent / "results.json", "development_sha256"),
            (HERE.parent / "source-tests.txt", "source_tests_sha256"),
        ):
            assert sha256(name.read_bytes()).hexdigest() == proof[field]
    print(json.dumps(result, indent=2))
