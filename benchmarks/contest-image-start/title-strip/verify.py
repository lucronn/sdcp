"""Recheck the color rule, the first driving decision and the complete registered comparison."""

import gzip
import json
import re
import sys
import tarfile
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from statistics import median

from PIL import ImageChops

HERE = Path(__file__).resolve().parent
original = run_path(str(HERE.parent / "check.py"))
from race_score import read_race_score  # noqa: E402
from road_pixels import track_image  # noqa: E402


def read(path):
    return json.loads(path.read_bytes())


@lru_cache(maxsize=512)
def strip(path):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == path.stem
    road = track_image(raw)
    screen, _ = read_race_score(road)
    if road is None:
        return screen, 0
    red, _, blue = road.crop((30, 8, 226, 50)).split()
    return screen, sum(ImageChops.subtract(blue, red).histogram()[81:])


def transition(folder, verified):
    with gzip.open(folder / "episode.json.gz") as source:
        recording = json.load(source)
    rows = recording["turns"]
    assert verified["tag"] == folder.name and verified["turns"] == len(rows)
    first_road = next(i for i, row in enumerate(rows) if row["race_screen"] == "racing")
    assert all(row["race_screen"] == "menu" for row in rows[:first_road])
    clocks = recording["clocks"]
    observed = []
    for i, row in enumerate(rows):
        key = recording["pictures"][f"opening/{row['frame']:05}.jpg"]
        assert key == row["image_sha256"]
        screen, blue = strip(folder.parent / "pictures" / (key + ".jpg"))
        assert screen == row["race_screen"]
        assert (blue > 500) == (
            row["tool"] == "press_key" and row["params"] == {"key": "Space"}
        )
        if i <= first_road:
            observed.append(
                {
                    "frame": row["frame"],
                    "image": key,
                    "blue_pixels": blue,
                    "screen": screen,
                    "tool": row["tool"],
                    "params": row["params"],
                    "cpu_ms": clocks[i]["agent_thread_cpu_ns"] / 1e6,
                    "relay_ms": clocks[i]["intervals"]["elapsed_ns"] / 1e6,
                }
            )
    return {
        "tag": folder.name,
        "observations": observed,
        "first_road_frame": rows[first_road]["frame"],
        "road_cpu_ms": observed[-1]["cpu_ms"],
        "road_relay_ms": observed[-1]["relay_ms"],
        "opening_cpu_ms": sum(x["cpu_ms"] for x in observed),
        "opening_relay_ms": sum(x["relay_ms"] for x in observed),
        "all_decisions_cpu_ms": sum(x["agent_thread_cpu_ns"] for x in clocks) / 1e6,
        "later_median_cpu_ms": median(
            x["agent_thread_cpu_ns"] for x in clocks[first_road + 1 :]
        )
        / 1e6,
        "pictured_points": verified["pictured_points"],
        "all_pictures_checked": len(rows),
    }


def history(run):
    return [(r["frame"], r["image"]) for r in run["observations"]]


def medians(series):
    return {
        key: round(median(r[key] for r in series), 3) if series else None
        for key in (
            "road_cpu_ms",
            "road_relay_ms",
            "opening_cpu_ms",
            "opening_relay_ms",
        )
    }


def host(name, protocol):
    summary = original["host_summary"](
        name, protocol, study=HERE, parent_identity=HERE / "parent.json", cpu_target=15
    )
    verified = {r["tag"]: r for r in summary["starts"]}
    series = {role: [] for role in ("parent", "trial")}
    matched = {role: [] for role in series}
    pairs, preserved = [], True
    for n, order in enumerate(protocol["pair_order"], 1):
        run = {}
        for role in order:
            tag = f"{n:02}-{role}"
            run[role] = transition(HERE / name / tag, verified[tag])
            series[role].append(run[role])
        p, t = run["parent"], run["trial"]
        equal = history(p) == history(t)
        if equal:
            assert [(r["tool"], r["params"]) for r in p["observations"]] == [
                (r["tool"], r["params"]) for r in t["observations"]
            ]
            for role in series:
                matched[role].append(run[role])
        preserved = preserved and t["pictured_points"] >= p["pictured_points"]
        pairs.append(
            {
                "pair": n,
                "same_opening_through_first_road": equal,
                "parent_first_road_frame": p["first_road_frame"],
                "trial_first_road_frame": t["first_road_frame"],
                "parent_opening_cpu_ms": round(p["opening_cpu_ms"], 3),
                "trial_opening_cpu_ms": round(t["opening_cpu_ms"], 3),
            }
        )
    compared = {r: medians(items) for r, items in matched.items()}
    matched_count = len(matched["trial"])
    counts = summary["circuit"]
    passes = {
        "first_title": summary["passed_cpu_target"],
        "at_least_three_matched_transitions": matched_count >= 3,
        "lower_cumulative_cpu": matched_count >= 3
        and median(x["opening_cpu_ms"] for x in matched["trial"])
        < median(x["opening_cpu_ms"] for x in matched["parent"]),
        "no_lower_short_score": preserved,
        "valid_short_controls": all(
            a["invalid_actions"] == 0 for a in summary["arms"].values()
        ),
        "complete_clean_circuit": counts["clean"] and counts["delivered"] == 596,
        "no_lower_circuit_outcome": all(
            g["trial_value"] >= g["selected_value"] for g in counts["games"].values()
        ),
    }
    return {
        "paired_first_turn": summary["arms"],
        "title_cpu_reduction_percent": summary["first_cpu_reduction_percent"],
        "faster_first_titles": summary["lower_cpu_pairs"],
        "identical_transitions": matched_count,
        "matched_medians_ms": compared,
        "all_medians_ms": {r: medians(items) for r, items in series.items()},
        "pairs": pairs,
        "series": series,
        "start_receipts": summary["starts"],
        "actions_and_pictures": summary["pairs"],
        "circuit": counts,
        "passed": passes,
    }


def check():
    protocol = read(HERE / "protocol.json")
    reports = {name: host(name, protocol) for name in protocol["hosts"]}
    eligible = all(all(r["passed"].values()) for r in reports.values())
    builds = [read(HERE / (h + "-build.json")) for h in reports]
    for h, b in zip(reports, builds, strict=True):
        archive = (
            HERE.parent.parent
            / "decision-timing/race-request-preparation"
            / (h + "-messages.tar.gz")
        )
        with tarfile.open(archive) as tape:
            wire = sha256(tape.extractfile("4.pb").read()).hexdigest()
        traces = [
            read(HERE / (h + "-profile-" + role + ".json"))
            for role in ("parent", "trial")
        ]
        assert traces[0]["image"] == traces[1]["image"]
        for role, t in zip(("parent", "candidate"), traces, strict=True):
            assert t["wire_sha256"] == wire and t["notebook"] == protocol[role]
            assert t["frame"] == 4 and t["action"] == ["press_key", {"key": "Space"}]
            calls = [
                e["function"] for e in t["events"] if e["phase"] == "first decision"
            ]
            assert calls.count("measure colors") == int(role == "parent")
            assert calls.count("read blue title strip") == int(role == "candidate")
        raw = (HERE / (h + "-suite.log")).read_bytes()
        assert sha256(raw).hexdigest() == b["suite_log_sha256"]
        match = re.search(rb"Ran (\d+) tests in [\d.]+s\s+OK\s*$", raw)
        assert match and int(match[1]) == b["tests"]
        assert (
            b["notebook"] == protocol["candidate"]
            and b["agent"] == protocol["candidate_agent"]
        )
    for k in (
        "tests",
        "suite_sha256",
        "suite_files",
        "builder",
        "available_native_helpers",
    ):
        assert builds[0][k] == builds[1][k]
    installed = read(HERE / "registry.json")
    expected = protocol["candidate"] if eligible else protocol["parent"]
    assert set(installed) == set(reports)
    assert all(
        r["sha256"] == expected
        and r["bytes"] > 0
        and r["resolved_filename"] == expected + ".ipynb"
        for r in installed.values()
    )
    return {
        "hosts": reports,
        "eligible": eligible,
        "installed_on_both_hosts": expected,
        "build_tests_per_host": builds[0]["tests"],
    }


if __name__ == "__main__":
    report = (
        host(sys.argv[1], read(HERE / "protocol.json")) if sys.argv[1:] else check()
    )
    print(json.dumps(report, indent=2))
