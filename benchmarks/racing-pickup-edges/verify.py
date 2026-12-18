"""Reconcile scores with organizer pictures and replay every generated course turn."""

import gzip
import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
from zlib import crc32

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "racing-pickups"
sys.path[:0] = [str(PRIOR), str(HERE.parent / "racing-reserve")]
from check import generated, lines, ordinary, read
from qualify import first_difference, track_witness

DATES = {"a": "2026-09-06", "b": "2026-09-07"}
MODES = ("parent", "candidate")


def regressions(ids):
    observed = read(HERE / "regressions.json")
    assert observed["source"] == ids["candidate_agent"]
    cases = read(PRIOR / "course-pictures.json")
    for now, earlier in zip(observed["partials"], cases, strict=True):
        data = (
            PRIOR / "course-pictures" / f"{now['seed']}-{now['frame']}.jpg"
        ).read_bytes()
        assert sha256(data).hexdigest() == now["photo"] == earlier["photo"]
        assert (
            now["visible"] == earlier["raw_blue"] and now["action"] == earlier["parent"]
        )
        assert now["action"] != earlier["candidate"]
    cloud = observed["collection"]
    final = read(PRIOR / "matched-inputs/packets.json")[-1]
    assert final["image"] == cloud["photo"] and final["frame"] == cloud["frame"] == 96
    assert (
        cloud["blue"] == 70 and cloud["kept"] == 0 and cloud["action"] == ["skip", {}]
    )
    earlier, rejected = [
        read(PRIOR / "course-runs" / f"04-{arm}.json.gz") for arm in ("base", "trial")
    ]
    restored = json.loads(
        gzip.decompress((HERE / "regression-course.json.gz").read_bytes())
    )
    assert restored["source"] == ids["candidate_agent"]
    assert (
        earlier["source"] == ids["parent_agent"]
        and restored["seed"] == earlier["seed"] == rejected["seed"]
    )
    assert (
        restored["rates"] == earlier["rates"] and restored["turns"] == earlier["turns"]
    )
    return {
        "partly_visible": [r["visible"] for r in observed["partials"]],
        "collection": cloud,
        "regression_points": [
            r["turns"][-1][-1][1] for r in (earlier, rejected, restored)
        ],
        "restored_identical_turns": len(restored["turns"]),
    }


def races(ids):
    result = {}
    for name, date in DATES.items():
        folder = HERE / "races" / name
        arms, turns = {}, {}
        for mode in MODES:
            outcome, rows = ordinary(mode, ids, folder, practice_date=date)
            arms[mode] = outcome
            turns[mode] = {r["frame"]: r for r in rows}
            samples = lines(folder / mode / "decision-timings.jsonl.gz")
            assert len(samples) == outcome["steps"]
            outcome["median_cpu_ms"] = round(
                median(r["agent_thread_cpu_ns"] for r in samples) / 1e6, 3
            )
        seed = crc32(f"sdcp-partial-{name}-20261218:off_line".encode()) & 0xFFFFFFFF
        assert all(
            row["seed"] == seed and row["wall_capped"] is None for row in arms.values()
        )
        assert arms["parent"]["layout"] == arms["candidate"]["layout"]
        order = MODES if name == "a" else tuple(reversed(MODES))
        first, second = [read(folder / mode / "entrant.json") for mode in order]
        assert (
            first["ready_ns"] < first["end_ns"] <= second["ready_ns"] < second["end_ns"]
        )
        left, right = (turns[mode] for mode in MODES)
        common = left.keys() & right.keys()
        differing = sum(
            (left[f]["tool"], left[f]["params"])
            != (right[f]["tool"], right[f]["params"])
            for f in common
        )
        result[name] = dict(
            date=date,
            seed=seed,
            **arms,
            common_turns=len(common),
            changed_moves=differing,
            first_changed_move=first_difference(left, right),
        )
    end_a = read(HERE / "races/a/candidate/entrant.json")["end_ns"]
    assert end_a <= read(HERE / "races/b/candidate/entrant.json")["ready_ns"]
    return result


def report():
    ids = read(HERE / "identity.json")
    assert sha256((HERE / "edges.patch").read_bytes()).hexdigest() == ids["patch"]
    hosts = {}
    for host in ("mac", "linux"):
        log = (HERE / (host + "-suite.log")).read_text()
        assert ids["candidate"] in log and ids["candidate_agent"] in log
        assert log.rstrip().endswith("OK")
        hosts[host] = int(re.search(r"^Ran (\d+) tests ", log, re.MULTILINE).group(1))
    regression = regressions(ids)
    courses = generated(ids, HERE / "course-runs", first_seed=90001, seed_step=1867)
    official = races(ids)
    witnesses = {
        m: track_witness(HERE / "races/a" / m, HERE / "races/b" / m) for m in MODES
    }
    base, trial = [courses["totals"][m] for m in ("base", "trial")]
    pair_gains = [
        p["candidate"]["points"] - p["parent"]["points"] for p in official.values()
    ]
    race_gate = (
        sum(pair_gains) > 0
        and all(gain >= 0 for gain in pair_gains)
        and all(
            p["candidate"]["race_endings"] <= p["parent"]["race_endings"]
            and all(p[m]["errors"] == 0 for m in MODES)
            for p in official.values()
        )
    )
    course_gate = (
        trial["finishes"] >= base["finishes"] and trial["points"] >= base["points"]
    )
    return {
        "identity": ids,
        "suites": hosts,
        "regressions": regression,
        "generated": courses,
        "organizer": official,
        "opening_witnesses": witnesses,
        "pictured_score_gains": pair_gains,
        "race_gate": race_gate,
        "generated_gate": course_gate,
        "qualifies_for_circuits": race_gate and course_gate,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
