"""Compare full supplemental clocks and compare each notebook to its own first camera."""

from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from outcomes import day
from audit import ledger
from native import read, save


def same_prefix(earlier, later):
    a, b = (read(p / "audit.json") for p in (earlier, later))
    assert a["notebook"] == b["notebook"] and a["pictured_date"] == b["pictured_date"]
    same_board = a["opening"] == b["opening"] and a["seed"] == b["seed"]
    second = {r["frame"]: r for r in ledger(later)}
    first = ledger(earlier)
    shared = [(r, second[r["frame"]]) for r in first if r["frame"] in second]
    return {
        "same_board": same_board,
        "first_run_decisions": len(first),
        "shared_decisions": len(shared),
        "same_jpeg": sum(r["image_sha256"] == s["image_sha256"] for r, s in shared),
        "same_reply": sum(
            (r["tool"], r["params"]) == (s["tool"], s["params"]) for r, s in shared
        ),
    }


def compare(initial, longer, packages, kit):
    config = read(HERE / "study.json")
    pins = {role: HERE / path for role, path in config["pins"].items()}
    previous = read(HERE.parent / "results.json")
    pairs = {}
    for case, first in config["original"].items():
        result = day(case, longer, packages, kit, config, pins)
        for role, player in result["players"].items():
            folder = longer / case / role
            receipt = read(folder / "practice.json")
            cap = receipt["rendering"].get("wall_s")
            assert cap == config["wall_s"]
            player["wall_allowance_s"] = cap
            player["overlap_with_first_run"] = same_prefix(
                initial / first / role, folder
            )
        pairs[case] = result
    diagnostic = previous["pairs"]["diagnostic"]
    full = all(p["eligible"] for p in pairs.values())
    return {
        "first_registered_gain_qualified": previous["practice_gain_qualified"],
        "diagnostic_on_default_allowance": diagnostic["trial_minus_selected"],
        "both_supplemental_pairs_complete": full,
        "neither_completed_fresh_peak_lower": all(
            p["trial_minus_selected"] >= 0 for p in pairs.values()
        )
        if full
        else None,
        "pairs": pairs,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in (
        "first_records",
        "extended_records",
        "parent",
        "trial",
        "kit",
        "output",
    ):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    save(
        args.output,
        compare(
            args.first_records,
            args.extended_records,
            {"parent": args.parent, "trial": args.trial},
            args.kit,
        ),
    )
