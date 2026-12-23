"""Reconcile the organizer's two native host archives with its decision clocks."""

from argparse import ArgumentParser
import json
from pathlib import Path
import runpy

from cadence import analyze

HERE = Path(__file__).resolve().parent
HOSTED = HERE.parents[2] / "submission-output/public-roster/hosted-linux"
ARCHIVES = {
    "aarch64": "f5d37f00531e28d424e519e4f1311c8a04fccc416e81cb95e57f5ec219152a01",
    "x86_64": "b546d6d24fe1172d53d244d53838a8924e0b1278ca7a8613563b792d87cd8a56",
}


def reconcile():
    verify_archive = runpy.run_path(str(HOSTED / "check.py"))["verify_archive"]
    result = {}
    for arch, expected in ARCHIVES.items():
        archive = HERE / ("stock-" + arch + ".zip")
        checked, details = verify_archive(archive, expected, arch, HERE / "inputs.json")
        cadence = analyze(details)
        previous = json.loads((HOSTED / arch / "summary.json").read_bytes())
        games = checked["full"]["games"]
        result[arch] = {
            "archive_sha256": expected,
            "notebook_sha256": checked["notebook"],
            "saves": checked["saves"],
            "participant": checked["full"]["participant"],
            "games": [
                {**{key: g[key] for key in ("game", "game_s", "drawn_frames", "applied_replies",
                                            "scheduled_decisions", "raw_score", "parquet_score", "problems")},
                 "cadence": cadence[g["game"]], "clock": g["clock"]}
                for g in games
            ],
            "finished_games": sum(not g["problems"] for g in games),
            "applied": sum(g["applied_replies"] for g in games),
            "scheduled": sum(g["scheduled_decisions"] for g in games),
            "reached": sum(g["reached_slots"] for g in cadence.values()),
            "previous_native_applied": sum(g["applied_replies"] for g in previous["full"]["games"]),
        }
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = reconcile()
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("Both raw native hosts reproduce their reported scores, saves and clocks.")
    else:
        print(json.dumps(result, indent=2))
