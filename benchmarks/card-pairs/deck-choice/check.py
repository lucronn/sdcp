"""Verify both complete recordings of the opening chooser and the selection decision."""

import argparse
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import circuit, game, read

sys.path.insert(0, str(HERE.parents[1] / "animated-number-merge" / "early-turns"))
from check_archive import inspect


def chooser_run(name, notebook, salt, archives):
    folder = HERE / name
    run = game(name, {"layout": None, "visible_pairs": []}, notebook, HERE)
    observation = read(folder / "observations.json")
    assert observation["salt"] == salt
    if archives:
        assert inspect(folder, archives / (name + ".tar.gz")) == observation["original"]
    with gzip.open(folder / "pictures.json.gz", "rt") as file:
        packets = json.load(file)
    ticks = set()
    for packet in packets:
        for seconds, picture in [
            *packet["recent"],
            (packet["seconds"], packet["image"]),
        ]:
            assert picture == run["opening"]
            ticks.add(round(seconds * 20))
    assert ticks == set(range(1, 1197))
    assert observation["controls"] == {"skip": run["replies"]}
    assert run["distinct_pictures"] == 1 and observation["finish"] == run["opening"]
    return {
        "notebook": notebook,
        "seed": run["seed"],
        "chooser_picture": run["opening"],
        "delivered_camera_samples": len(ticks),
        "last_picture_s": max(ticks) / 20,
        "replies": run["replies"],
        "clicks": run["clicks"],
        "matching_replay_prefix": read(folder / "replay.json")["matching_prefix"],
        "clean_clock": run["clean_clock"],
        "pictured_pairs": 0,  # Every delivered picture is the same six-deck chooser.
    }


def report(archives):
    repair = HERE.parent / "rejections"
    identity = read(repair / "identity.json")
    fixture = read(HERE / "fixture.json")
    runs = {
        name: chooser_run(name, identity[role], fixture["seed_salt"], archives)
        for name, role in (("deck-installed", "baseline"), ("deck-repair", "candidate"))
    }
    installed, candidate = runs["deck-installed"], runs["deck-repair"]
    assert candidate["seed"] == installed["seed"]
    assert candidate["chooser_picture"] == installed["chooser_picture"]
    public = circuit(identity, repair)
    criteria = {
        "five_pairs": candidate["pictured_pairs"] == 5,
        "more_pairs_than_installed": candidate["pictured_pairs"]
        > installed["pictured_pairs"],
        "both_clocks_clean": all(run["clean_clock"] for run in runs.values()),
        "both_replays_exact": all(
            run["matching_replay_prefix"] == run["replies"] for run in runs.values()
        ),
        "four_public_games_match": all(
            row["clean"]
            and row["all_turns"]
            and row["same_pictures"] == row["same_controls"] == 149
            for row in public.values()
        ),
    }
    return {
        "registration": fixture["registration"],
        "games": runs,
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
    result = report(args.archives)
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
