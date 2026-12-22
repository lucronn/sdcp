"""Reconcile the fresh October runs and their original camera references."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "retry-keys/qualification"))
from courses import check, compare_until, read, recovery, reply_times


def compare(games, reference):
    course = read(HERE.parent / "retry-keys/qualification/protocol.json")["cases"]["B"]
    builds = read(HERE / "builds.json")
    first = games / "B-baseline"
    second = games / "B-candidate"
    report = {}
    for role, folder in (("baseline", first), ("candidate", second)):
        result = check(games, "B", role, builds[role], course=course)
        stats = read(folder / "gga_run_details.json")["per_game_results"][0][
            "render_stats"
        ]
        result["clean"] &= stats["game_s"] == 45 and not any(
            stats[k]
            for k in (
                "input_timeouts",
                "hangs",
                "relaunch_reasons",
                "wall_capped_s",
                "reader_lost",
                "observer_failures",
            )
        )
        first_loss = result["endings"][0]["frame"] if result["endings"] else 897
        audit = recovery(folder, result, first, first_loss)
        report[role] = {
            "clean": result["clean"],
            "seed": result["seed"],
            "drawn": result["drawn"],
            "replies": result["replies"],
            "camera_frames": result["camera_frames"],
            "first_life_relay": reply_times(folder, first_loss),
            "gates_per_flight": list(result["attempts_with_crossings"].values()),
            "losses": result["endings"],
            "requests": audit["requests"],
            "sessions": audit["sessions"],
        }
    report["same"] = compare_until(first, second, 896)
    report["released_vs_archive"] = compare_until(first, reference, 896)
    old, new = report["baseline"], report["candidate"]
    exact = {"controls": 224, "frames": 896}
    report["qualifies"] = (
        report["same"] == report["released_vs_archive"] == exact
        and all(
            v["clean"] and v["drawn"] == 900 and v["camera_frames"] == 896
            for v in (old, new)
        )
        and all(
            old[k] == new[k]
            for k in ("seed", "gates_per_flight", "losses", "requests", "sessions")
        )
        and new["gates_per_flight"] == [5, 1]
        and len(new["sessions"]) == 1
        and bool(new["sessions"][0]["reset"])
    )
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("games", "reference", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    value = compare(args.games, args.reference)
    args.output.write_text(json.dumps(value, indent=2) + "\n")
    print(
        value["same"],
        value["qualifies"],
        {r: value[r]["first_life_relay"] for r in ("baseline", "candidate")},
    )
