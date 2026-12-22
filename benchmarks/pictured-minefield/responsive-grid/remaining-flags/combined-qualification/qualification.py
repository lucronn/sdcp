"""Recompute the direct comparisons and check the five archived move-for-move controls."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def measure(cameras, stock):
    builds = read(HERE / "builds.json")
    historical = read(HERE / "five-originals.json")
    earlier = read(HERE.parent / "unchanged-squares/qualification-results.json")
    prior = {}
    for case in "abcde":
        previous = earlier["games"][case]["board"]["players"]["trial"]
        records = {}
        for role in ("release", "trial"):
            item = historical[role]
            assert item["source_notebook"] == builds[role]["notebook"]
            row = item["boards"][case]
            assert row["matched"] == 299 and row["first_difference"] is None
            records[role] = row["camera_sha256"]
        assert records["release"] == records["trial"]
        assert (
            previous["clean"]
            and previous["decisions"] == 299
            and previous["frames"] == 1200
        )
        assert previous["notebook"] == builds["release"]["notebook"]
        assert previous["win"] == (case in "abce")
        prior[case] = {
            "same_controls": 299,
            "viewport": previous["viewport"],
            "recorded_win": previous["win"],
            "camera_sha256": records["trial"],
        }

    direct = {}
    for case in ("f", "l"):
        result = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    HERE.parent / "counted-endgame/check_endgame.py",
                    cameras,
                    case,
                    "--study",
                    HERE,
                ]
            )
        )
        a, b = result["players"]["release"], result["players"]["trial"]
        assert (
            a["notebook"] == builds["release"]["notebook"]
            and b["notebook"] == builds["trial"]["notebook"]
        )
        assert a["opening"] == b["opening"] and a["seed"] == b["seed"]
        assert result["passed"] and all(
            x["clean"]
            and x["decisions"] == 299
            and x["drawn"] == 1200
            and x["action_errors"] == 0
            and x["all_clicks_acknowledged"]
            for x in (a, b)
        )
        if case == "f":
            assert b["won"] and b["safe"] == 80 and b["flags"] == 20
        else:
            assert b["safe"] >= a["safe"] and (not a["won"] or b["won"])
        direct[case] = result

    compatibility = json.loads(
        subprocess.check_output(
            [
                sys.executable,
                HERE.parents[3] / "three-in-a-row/check_compatibility.py",
                stock,
                "--study",
                HERE,
                "--source-tests",
                "618",
                "628",
            ]
        )
    )
    assert compatibility == read(stock / "comparison.json") and compatibility["passed"]
    assert len(compatibility["stock"]) == 4 and set(compatibility["save_layouts"]) == {
        "flat",
        "nested",
    }
    for metric in ("matching_controls", "matching_pictures"):
        assert sum(g[metric] for g in compatibility["stock"].values()) == 596
    return {
        "passed": True,
        "builds": builds,
        "historical": prior,
        "native_pairs": direct,
        "stock": compatibility,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cameras", type=Path)
    cli.add_argument("stock", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    measurement = measure(args.cameras.resolve(), args.stock.resolve())
    if args.check:
        if measurement != read(args.check):
            raise SystemExit("Qualification differs")
        print(
            "Reproduced two native pairs, five replay checks and all four short stock comparisons."
        )
    else:
        print(json.dumps(measurement, indent=2))
