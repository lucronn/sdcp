"""Recount the registered comparisons and the host-matched public starter circuits."""

import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent


def stock(host, baseline, candidate, book):
    selected = HERE.parent / "prepared"
    compare = run_path(str(selected / "stock_check.py"))["compare"]
    return compare(
        host,
        baseline,
        candidate,
        book,
        selected=selected,
        study=HERE,
        archives="archives.json",
    )


def qualify(ubuntu, mac, circuits):
    if set(ubuntu) != {"development", "fresh-a", "fresh-b"} or set(circuits) != {
        "ubuntu",
        "mac",
    }:
        raise ValueError("Missing first attempt")
    fresh = {case: v for case, v in ubuntu.items() if case.startswith("fresh")}
    changes = {
        case: {
            k: r["runs"]["trial"][k] - r["runs"]["selected"][k]
            for k in ("confirmed_swaps", "won_s")
        }
        for case, r in fresh.items()
        if all(p["won_s"] is not None for p in r["runs"].values())
    }
    checks = {
        "all_registered_clocks_and_wins": all(
            r["passed"] for r in [*ubuntu.values(), mac]
        ),
        "fresh_boards_complete": len(changes) == 2
        and all(r["passed"] for r in fresh.values()),
        "at_least_one_fresh_gain": any(
            d["confirmed_swaps"] < 0 for d in changes.values()
        ),
        "no_fresh_regression": len(changes) == 2
        and all(d["confirmed_swaps"] <= 0 for d in changes.values()),
        "stock_games_match": all(row["passed"] for row in circuits.values()),
        "both_native_save_layouts": circuits["ubuntu"]["save_layouts"]
        == ["flat", "nested"],
    }
    return {
        "checks": checks,
        "fresh_changes": changes,
        "eligible": all(checks.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    root = cli.parse_args().folder
    read = lambda p: json.loads(p.read_bytes())
    print(
        json.dumps(
            qualify(
                read(root / "ubuntu.json"),
                read(root / "mac.json"),
                {h: read(root / (h + "-stock.json")) for h in ("mac", "ubuntu")},
            ),
            indent=2,
        )
    )
