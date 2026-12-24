"""Rebuild the measured round counts and check the earlier full-sequence game."""

import json
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from score import HERE, read, score


def wheel_comparison(selected, trial):
    def records(root):
        pictures = read(root / "pictures.json")
        turns = [
            json.loads(t) for t in (root / "turns.jsonl").read_bytes().splitlines()
        ]
        (game,) = read(root / "gga_run_details.json")["per_game_results"]
        assert game["elapsed_s"] == 60 and game["status"] == "ok"
        assert (
            game["picture_stats"]["drawn"] == 1200
            and game["cadence_stats"]["replies"] == 299
        )
        assert not game["action_errors"] and not game["dropped"]
        assert [r["frame"] for r in turns] == list(range(4, 1197, 4))
        views = [(round(t * 20), k) for p in pictures for t, k in p["recent"]]
        assert [t for t, k in views] == list(range(1, 1197))
        for key in {key for _, key in views}:
            assert (
                sha256((root / "pictures" / (key + ".jpg")).read_bytes()).hexdigest()
                == key
            )
        return (
            [(r["tool"], r["params"]) for r in turns],
            views,
            read(root / "practice.json"),
        )

    old, new = records(selected), records(trial)
    builds = read(HERE / "builds.json")
    assert old[2]["notebook_sha256"] == builds["release"]["notebook"]
    assert new[2]["notebook_sha256"] == builds["trial"]["notebook"]
    assert old[2]["seed"] == new[2]["seed"]
    controls = sum(a == b for a, b in zip(old[0], new[0], strict=True))
    pictures = sum(a == b for a, b in zip(old[1], new[1], strict=True))
    historical = read(HERE.parent / "last-flash/results.json")["games"]["e"]["trial"]
    assert (
        historical["notebook"] == old[2]["notebook_sha256"]
        and historical["seed"] == old[2]["seed"]
    )
    # Matching all JPEG bytes includes the center counter in every pictured round.
    return {
        "seed": old[2]["seed"],
        "selected_completed": historical["pictured_peak"],
        "compared_decisions": len(old[0]),
        "compared_frames": len(old[1]),
        "matching_controls": controls,
        "matching_camera_frames": pictures,
        "final_picture_matches": old[1][-1] == new[1][-1],
    }


def report(root):
    labels = read(HERE / "labels.json")
    results = {}
    for case in ("development", "fresh", "transfer"):
        pair = {}
        for role in ("release", "trial"):
            suffix = "final" if role == "trial" and case == "development" else role
            pair[role] = score(root / f"{case}-{suffix}", labels[case], role)
        assert pair["release"]["opening"] == pair["trial"]["opening"]
        assert pair["release"]["seed"] == pair["trial"]["seed"]
        results[case] = pair
    return {
        "three_round_minimum_met_on_both_boards": all(
            results[case]["trial"]["completed"] >= 3 for case in ("fresh", "transfer")
        ),
        "cases": results,
        "wheel": wheel_comparison(root / "selected-wheel", root / "original-wheel"),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    measured = report(args.records)
    target = HERE / "results.json"
    if args.write:
        target.write_text(json.dumps(measured, indent=2) + "\n")
    else:
        assert measured == read(target)
    print(
        {
            case: [pair[r]["completed"] for r in ("release", "trial")]
            for case, pair in measured["cases"].items()
        }
    )
    print(measured["wheel"])
