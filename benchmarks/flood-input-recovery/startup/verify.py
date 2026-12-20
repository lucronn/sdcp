"""Verify the before-and-after participant clocks against every public game receipt."""

from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory

from build import HERE, rebuild
from library_check import check as check_libraries

CONTROL = HERE.parent
BENCH = CONTROL.parent
GC = BENCH / "decision-timing/decision-thread-gc/source/practice_gc_report.py"
CLOCK = runpy.run_path(str(GC))
PRACTICE = runpy.run_path(str(BENCH / "pictured-toggle-puzzle/check_practice.py"))[
    "check_saved_notebook"
]


def read(path):
    return json.loads(path.read_bytes())


def packed(folder, name):
    return json.loads(gzip.decompress((folder / name).read_bytes()))


def boot(folder, trial):
    lines = (folder / "server.log").read_text().splitlines()
    starts = [
        i for i, s in enumerate(lines) if s.startswith("[SDCP] Startup collection")
    ]
    loads = [
        i
        for i, s in enumerate(lines)
        if s.startswith("[GGA InferenceServer] Loaded agent:")
    ]
    assert len(loads) == 1 and len(starts) == int(trial)
    if not trial:
        return None
    idx = starts[0]
    assert loads[0] < idx
    match = re.fullmatch(
        r"\[SDCP\] Startup collection reclaimed (\d+) objects in (\d+\.\d{3}) ms",
        lines[idx],
    )
    assert match
    return dict(objects=int(match[1]), wall_ms=float(match[2]))


def trace(folder, gc_file, book, ids, role):
    games, healthy, gaps = PRACTICE(folder, ids, role, book)
    records = CLOCK["indexed"](
        [
            json.loads(line)
            for line in gzip.decompress(gc_file.read_bytes()).splitlines()
        ]
    )
    receipt = packed(folder, "circuit.json.gz")
    clocks = packed(folder, "clocks.json.gz")
    costs = {}
    focal = None
    for name in receipt["order"]:
        calls = clocks[name]
        rows = receipt["games"][name]["turns"]
        full = []
        counts = Counter()
        wall = cpu = thread_total = wall_total = 0
        peak = 0
        for index, (turn, call) in enumerate(zip(rows, calls, strict=True)):
            assert turn["frame"] == call["frame"]
            event = records.pop(CLOCK["key"](call["agent_clock"]))
            total, thread = CLOCK["interval_totals"](event, call)
            wall += total
            cpu += thread
            thread_total += call["agent_thread_cpu_ns"]
            wall_total += call["agent_wall_ns"]
            peak = max(peak, call["relay_ms"])
            for interval in event["intervals"]:
                n = interval["generation"]
                counts[n] += 1
                if n == 2:
                    full.append(
                        dict(
                            frame=call["frame"],
                            wall_ms=CLOCK["ms"](
                                interval["end_ns"] - interval["start_ns"]
                            ),
                            cpu_ms=CLOCK["ms"](interval["thread_cpu_ns"]),
                            objects=interval["collected"],
                        )
                    )
            if name == "blarglike" and turn["frame"] == 512:
                if index + 1 < len(rows):
                    following = rows[index + 1]
                    delivery = following["previous"]
                    assert (
                        delivery["frame"] == following["frame"]
                        and delivery["tool"] == turn["tool"]
                        and delivery["ok"] is True
                    )
                focal = dict(
                    picture=turn["image_sha256"],
                    action=[turn["tool"], turn["params"]],
                    next_frame=rows[index + 1]["frame"]
                    if index + 1 < len(rows)
                    else None,
                    **CLOCK["characterize"](call, event),
                )
        costs[name] = dict(
            calls=len(rows),
            counts=[counts[i] for i in range(3)],
            full=full,
            collection_wall_ms=CLOCK["ms"](wall),
            collection_cpu_ms=CLOCK["ms"](cpu),
            callback_total_cpu_ms=CLOCK["ms"](thread_total),
            callback_total_wall_ms=CLOCK["ms"](wall_total),
            max_relay_ms=peak,
        )
    assert not records
    return dict(
        boot=boot(folder, role == "candidate"),
        games=games["games"],
        clean=bool(healthy and games["clean"]),
        turns=games["delivered"],
        gaps=gaps,
        costs=costs,
        focal=focal,
    )


def inspect(host, tag):
    ids = read(HERE / "identity.json")
    old_ids = read(CONTROL / "identity.json")
    assert old_ids["candidate"] == ids["control"]
    ids = dict(ids, control_agent=old_ids["candidate_agent"])
    old = CONTROL / (host + "-public")
    new = HERE / tag
    for folder, case in [(CONTROL, host + "-public"), (HERE, tag)]:
        assert read(folder / (case + "-exit.json")) == dict(case=case, exit=0)
    assert read(old / "runtime.json") == read(new / "runtime.json")
    start = trace(
        old,
        HERE / (host + "-control-gc.jsonl.gz"),
        CONTROL / "candidate.ipynb",
        ids,
        "control",
    )
    trial = trace(
        new, new / "decision-gc.jsonl.gz", HERE / "candidate.ipynb", ids, "candidate"
    )
    assert start["games"].keys() == trial["games"].keys()
    outcomes = {}
    for name, base in start["games"].items():
        test = trial["games"][name]
        assert all(base[k] == test[k] for k in ("unit", "lower_bound", "seed"))
        outcomes[name] = [base["value"], test["value"]]
    a, b = start["focal"], trial["focal"]
    same = bool(a and b and a["action"] == b["action"] and a["picture"] == b["picture"])
    criteria = dict(
        delivery=trial["clean"] and trial["turns"] == 596,
        outcomes=all(y >= x for x, y in outcomes.values()),
        no_full_collections=not any(g["full"] for g in trial["costs"].values()),
        matched_focal=same,
        startup=0 <= trial["boot"]["wall_ms"] < 500,
    )
    if host == "linux":
        witness = BENCH / "maze-intercept-exit/linux-frame-512.jpg"
        assert a["picture"] == sha256(witness.read_bytes()).hexdigest()
        assert a["next_frame"] == 520 and start["gaps"][0]["issued_frame"] == 512
        criteria["focal_cpu_halved"] = (
            same and b["callback_cpu_ms"] <= a["callback_cpu_ms"] / 2
        )
    return dict(criteria=criteria, outcomes=outcomes, control=start, trial=trial)


def first():
    ids = read(HERE / "identity.json")
    builds = read(HERE / "builds.json")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "trial.ipynb"
        assert (
            rebuild(CONTROL / "candidate.ipynb", path)
            == ids["candidate"]
            == builds["rebuilt_notebook"]
        )
        assert path.read_bytes() == (HERE / "candidate.ipynb").read_bytes()
    libraries = check_libraries()
    assert libraries["linux_all_files_identical"] and all(
        v["same_sections"] for v in libraries["mac"].values()
    )
    hosts = {}
    criteria = {}
    for host in ("mac", "linux"):
        suite = (HERE / (host + "-suite.txt")).read_text().rstrip()
        tests = int(re.search(r"Ran (\d+) tests? in ", suite).group(1))
        native = read(HERE / (host + "-native.json"))
        assert (
            native["normal_build"] == native["notebook"] == ids["candidate"]
            and native["builder"] == builds["builder_after"]
        )
        assert (
            native["registry"] == ids["parent"]
            and native["flood"] == ids["module"]
            and native["agent"] == ids["agent"]
        )
        result = inspect(host, host + "-public")
        hosts[host] = dict(
            tests=tests,
            all_game_turns=[result["control"]["turns"], result["trial"]["turns"]],
            **result,
        )
        criteria[host + "_source_suite"] = tests == 407 and suite.endswith("OK")
        criteria.update({host + "_" + k: v for k, v in result["criteria"].items()})
    return dict(
        parent=ids["parent"],
        control=ids["control"],
        candidate=ids["candidate"],
        hosts=hosts,
        criteria=criteria,
        libraries=libraries,
        repeat_required=all(criteria.values()),
    )


if __name__ == "__main__":
    print(
        json.dumps(first() if len(sys.argv) == 1 else inspect(*sys.argv[1:]), indent=2)
    )
