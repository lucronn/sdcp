"""Apply the preregistered promotion checks to the unmodified scorecards."""

import argparse
import json
from pathlib import Path

from run import CASES, PILOT, read

GAMES = {"off_line", "blarglike", "cavebots", "asteroid_capitalist"}


def qualify(scores, traces, runtimes, packages, stock):
    if any(set(data) != set(CASES) for data in (scores, traces, runtimes)):
        raise ValueError("One or more registered puzzle runs are missing")
    if set(packages) != set(CASES) | {"stock"} or set(stock) != {"ubuntu", "mac"}:
        raise ValueError("Missing package or starter circuit")
    candidate = read(PILOT / "package.json")
    previous = read(PILOT / "release.json")
    clean = True
    faster = {}
    for key, case in CASES.items():
        s = scores[key]
        if (s["case"], s["shuffle"], s["rows"], s["columns"], s["seconds"]) != (
            key,
            case[2],
            case[1],
            case[0],
            case[4],
        ):
            raise ValueError("Different board or clock for " + key)
        left, right = (s["runs"][role] for role in ("selected", "trial"))
        if not (
            left["notebook"] == previous["notebook"]
            and right["notebook"] == candidate["notebook"]
        ):
            raise ValueError("Different notebook in " + key)
        clean &= (
            s["identical_opening"]
            and s["passed"]
            and all(
                r["complete"]
                and r["clean_clock"]
                and r["turns"] == 449
                and r["camera_frames"] == 1796
                and r["clean_observed_receipts"] == 448
                and r["consecutive_solved_readings"] >= 2
                for r in (left, right)
            )
        )
        faster[key] = {
            "slides": right["confirmed_swaps"] - left["confirmed_swaps"],
            "seconds": round(right["won_s"] - left["won_s"], 3)
            if None not in (right["won_s"], left["won_s"])
            else None,
        }
    fresh = [faster["fresh-a"], faster["fresh-b"]]
    known = scores["known"]["runs"]
    checks = {
        "all_registered_first_attempts_complete": bool(clean),
        "known_63_and_43": (
            known["selected"]["confirmed_swaps"],
            known["trial"]["confirmed_swaps"],
        )
        == (63, 43)
        and faster["known"]["seconds"] is not None
        and faster["known"]["seconds"] < 0,
        "at_least_one_unseen_slide_gain": any(x["slides"] < 0 for x in fresh),
        "no_unseen_regression": all(x["slides"] <= 0 for x in fresh),
        "fresh_game_times_agree": all(
            x["seconds"] is not None
            and (x["seconds"] < 0 if x["slides"] < 0 else abs(x["seconds"]) <= 0.2)
            for x in fresh
        ),
        "all_linux_candidate_decisions_reproduced": all(
            t["matching_decisions"] == 449 and t["comparisons"] for t in traces.values()
        ),
        "loaded_native_planner": all(
            r["host"] == "Linux"
            and r["machine"] == "x86_64"
            and r["mapped_in_candidate_replay"]
            for r in runtimes.values()
        ),
        "complete_frozen_package": candidate["installed_tests"] == 941
        and all(p == candidate for p in packages.values()),
        "unchanged_starter_circuits": all(
            host == report["host"]
            and report["previous"] == previous["notebook"]
            and report["candidate"] == candidate["notebook"]
            and report["passed"]
            and set(report["games"]) == GAMES
            and all(
                g["qualifies"]
                and g["matching_pictures"] == g["matching_controls"] == 149
                for g in report["games"].values()
            )
            for host, report in stock.items()
        ),
        "both_linux_save_layouts": stock["ubuntu"]["save_layouts"]
        == ["flat", "nested"],
    }
    return {
        "checks": checks,
        "observed_changes": faster,
        "eligible": all(checks.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    a = cli.parse_args()
    r = qualify(
        *(
            read(a.folder / name)
            for name in (
                "scores.json",
                "traces.json",
                "runtimes.json",
                "packages.json",
                "stock.json",
            )
        )
    )
    print(json.dumps(r, indent=2))
