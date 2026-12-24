"""Check the full-decision timings, race scores, public games and notebook save layouts."""

from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
import subprocess
import sys

from driver_profile import HERE, read, summarize

sys.path.insert(0, str(HERE.parent / "after-result-card/fresh-roads"))
from stock import measure as stock_measure


def timing(assets):
    with gzip.open(assets / "mac-decision-samples.json.gz", "rt") as source:
        mac = summarize(json.load(source))
    raw = subprocess.check_output(
        ["tar", "-xOf", assets / "linux-profile.tar.zst", "./samples.json"]
    )
    linux = summarize(json.loads(raw))
    assert mac == read(HERE / "timing.json")
    assert linux == read(HERE / "linux-timing.json") and linux["roads"] == mac["roads"]
    assert mac["host"]["machine"] == "arm64" and linux["host"]["machine"] == "x86_64"
    return mac, linux


def measure(work, assets):
    mac, linux = timing(assets)
    games = stock_measure(work, HERE)
    builds = read(HERE / "builds.json")
    package = read(HERE / "package.json")
    roads = read(HERE / "fresh-roads.json")["roads"]
    historical = read(HERE / "other-games.json")
    fresh = all(
        row["complete"]
        and row["comparison"]["differing_pictures"]
        == row["comparison"]["differing_requests"]
        == 0
        and row["attempts"][row["selected"]]["trial"]
        == row["attempts"][row["selected"]]["release"]
        for row in roads.values()
    )
    observed = [road["audit"] for road in mac["roads"].values()]
    checks = {
        "faster_full_decisions_on_mac_and_linux": all(
            report["timing"]["trial"]["total_cpu_ms"]
            < report["timing"]["release"]["total_cpu_ms"]
            for report in (mac, linux)
        ),
        "eight_familiar_races": len(observed) == 8
        and all(r["matched_replies"] == 599 for r in observed)
        and sum(r["identical_masks"] for r in observed) == 4772,
        "fresh_roads": fresh
        and set(roads) == set(read(HERE / "courses.json")["unseen"])
        and len(
            {r["attempts"][r["selected"]]["release"]["layout"] for r in roads.values()}
        )
        == len(roads)
        == 2,
        "mac_organizer_circuit": len(games["mac"]) == 4
        and all(
            game["controls"]
            == game["decision_pictures"]
            == game["per_driver_replies"]
            == 149
            for game in games["mac"].values()
        ),
        "ubuntu_stock_pairs": len(games["ubuntu"]) == 3
        and all(
            row["passed"] and row["controls"] == 149 and row["camera_frames"] == 596
            for row in games["ubuntu"].values()
        ),
        "both_save_layouts": set(games["saves"]) == {"flat", "nested"},
        "other_recorded_games": historical["candidate"] == package["notebook"]
        and sum(r["matching"] for r in historical["games"].values()) == 746,
        "tested_package": builds["trial"]["notebook"] == package["notebook"]
        and builds["trial"]["agent"] == package["agent"]
        and package["installed_tests"] == 759
        and len(package["native_helpers"]) == 6,
    }
    result = {
        "checks": checks,
        "eligible": all(checks.values()),
        "candidate": builds["trial"]["notebook"],
        "previous": builds["release"]["notebook"],
    }
    return {"stock.json": games, "qualification.json": result}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for name, result in measure(args.work.resolve(), args.assets.resolve()).items():
        if args.write:
            (HERE / name).write_text(json.dumps(result, indent=2) + "\n")
        else:
            assert result == read(HERE / name)
    print(result)
