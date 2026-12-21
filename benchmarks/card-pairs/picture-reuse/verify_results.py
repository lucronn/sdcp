"""Reconcile the timing report with published turn streams and the fresh practice."""

import argparse
import gzip
import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median

from measure import BOOKS, GAMES, HERE

PLAYING = HERE.parent / "deck-choice" / "playing"
sys.path.insert(0, str(PLAYING))
from check import pictured
from align_faces import aligned_icons
sys.path.insert(0, str(PLAYING / "smaller-board"))
from evidence import audit
from verify import game, read


def verify():
    report = read(HERE / "timing.json")
    assert report["books"] == BOOKS and tuple(report["games"]) == GAMES
    timings = {}
    for name, result in report["games"].items():
        archive = PLAYING / ("smaller-board" if name == "smaller-candidate" else "") / name
        data = gzip.decompress((archive / "turns.jsonl.gz").read_bytes())
        assert sha256(data).hexdigest() == result["turns_sha256"]
        rows = list(map(json.loads, data.splitlines()))
        assert [r["frame"] for r in rows] == list(range(4, 1200, 4))
        assert result["turns"] == len(rows)
        actions = sha256()
        for r in rows:
            actions.update(json.dumps([r["frame"], r["tool"], r["params"]], sort_keys=True, separators=(",", ":")).encode() + b"\n")
        assert actions.hexdigest() == result["controls_sha256"]
        assert result["consecutive_repeats"] == sum(a["image_sha256"] == b["image_sha256"] for a,b in zip(rows, rows[1:]))
        pairs = result["paired_cpu_ms"]
        assert len(pairs) == 5 and all(set(p) == set(BOOKS) and min(p.values()) > 0 for p in pairs)
        savings = median(1 - p["candidate"] / p["installed"] for p in pairs)
        assert result["median_paired_saving"] == savings
        timings[name] = round(100 * savings, 2)
    fresh = HERE / "fresh"
    live = game("fresh", {"layout": None, "visible_pairs": []}, BOOKS["candidate"], HERE)
    obs, matches = read(fresh / "observations.json"), read(fresh / "matches.json")
    assert obs["salt"] == "card-picture-reuse-h"
    initial = read(fresh / "initial-matches.json")
    pictured(fresh, initial, obs, native_faces=True, center_native=True)
    pictured(fresh, matches, obs, native_faces=True, center_native=True, icons=aligned_icons)
    assert audit(fresh, matches, icons=aligned_icons) == read(fresh / "picture-audit.json")
    assert read(fresh / "previous-notebook-replay.json") == {"matching_prefix": 299, "first_change": None}
    packets = json.loads(gzip.decompress((fresh / "pictures.json.gz").read_bytes()))
    assert (packets[0]["info"]["width"], packets[0]["info"]["height"]) == (840, 700)
    source_tests = (HERE / "source-tests.txt").read_text()
    tests = re.search(r"Ran (\d+) tests in [\d.]+s\n\nOK\s*$", source_tests)
    assert tests and int(tests[1]) >= 438
    criteria = dict(
        timings=all(report["games"][name]["median_paired_saving"] >= .10 for name in GAMES),
        source_tests=int(tests[1]),
        complete_clock=live["clean_clock"] and live["replies"] == 299,
        pictured_pairs=matches["pictured_pairs"],
    )
    selected = all((criteria["timings"], criteria["complete_clock"], criteria["pictured_pairs"] == 5))
    return {
        "timing_savings_percent": timings, "matched_turns": sum(r["turns"] for r in report["games"].values()),
        "repeat_pictures": sum(r["consecutive_repeats"] for r in report["games"].values()),
        "first_pass_pairs": initial["pictured_pairs"], "fresh_decisions": live["replies"], "fresh_controls": obs["controls"], "fresh_seed": obs["seed"],
        "pair_times_s": [m["seconds"] for m in matches["matches"]], "criteria": criteria,
        "selected": BOOKS["candidate" if selected else "installed"],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = verify()
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
