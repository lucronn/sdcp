"""Reconcile the two regular builds, puzzle replays, profile requests and installed notebooks."""

import gzip
import json
import tarfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPLIT = HERE.parent / "pictured-toggle-puzzle/split-grid-lines"


def read(path):
    return json.loads(path.read_bytes())


def verify():
    identity = read(HERE / "identity.json")
    measured = read(HERE / "results.json")
    original = read(SPLIT / "results.json")
    puzzles = read(HERE / "mac/puzzle-replay.json")
    assert puzzles == read(HERE / "linux/puzzle-replay.json")
    assert set(puzzles) == set(original)
    for tag, replay in puzzles.items():
        assert (replay["checked_decisions"], replay["clicks"]) == (
            original[tag]["observations"],
            original[tag]["clicks"],
        )
    builds = {}
    profiled = {}
    for host in ("mac", "linux"):
        built = read(HERE / (host + "-build.json"))
        earlier = read(SPLIT / (host + "-build.json"))
        assert (
            built["candidate"] == identity["candidate"]
            and built["helper"] == identity["module"]
        )
        for key in (
            "ordinary_builder",
            "suite_files",
            "suite_manifest_sha256",
            "tests_passed",
        ):
            assert built[key] == earlier[key]
        builds[host] = built["tests_passed"]
        archive = (
            HERE.parent
            / "decision-timing/race-request-preparation"
            / (host + "-messages.tar.gz")
        )
        with tarfile.open(archive) as tape:
            wire = sha256(tape.extractfile("4.pb").read()).hexdigest()
        profiled[host] = {}
        for role, id_key in (("parent", "parent"), ("trial", "candidate")):
            trace = read(HERE / host / ("profile-" + role + ".json"))
            assert (
                trace["wire_sha256"] == wire and trace["notebook"] == identity[id_key]
            )
            assert all(trace["image"] == r["opening"] for r in measured[host]["starts"])
            assert trace["frame"] == 4 and trace["action"] == [
                "press_key",
                {"key": "Space"},
            ]
            stages = {}
            for event in trace["events"]:
                functions = stages.setdefault(event["phase"], {})
                key = event["function"]
                functions[key] = functions.get(key, 0) + event["thread_cpu_ns"]
            readers = [e for e in trace["events"] if e["function"] == "standard readers"]
            phases = ["first decision"] if role == "parent" else ["construct", "first decision"]
            assert [e["phase"] for e in readers] == phases
            assert set(readers[0]["added_formats"]) == {"BMP", "DIB", "GIF", "JPEG", "PNG", "PPM"}
            if role == "trial":
                assert readers[1]["added_formats"] == []
            assert (
                "read road" in stages["first decision"]
                and "measure colors" in stages["first decision"]
            )
            profiled[host][role] = {
                "step_thread_cpu_ms": round(trace["step_thread_cpu_ns"] / 1e6, 3),
                "nested_cpu_ms": {
                    stage: {k: round(v / 1e6, 3) for k, v in times.items()}
                    for stage, times in stages.items()
                },
                "formats_added": [
                    [event["phase"], event["added_formats"]]
                    for event in trace["events"]
                    if event.get("added_formats")
                ],
            }
    process = read(HERE / "linux/process.json")
    clocks = json.loads(
        gzip.decompress((HERE / "linux/ordinary/clocks.json.gz").read_bytes())
    )
    assert clocks["off_line"][0]["agent_clock"]["session"] == process["clock_session"]
    assert process["notebook"] == identity["candidate"]
    assert process["threads"] == {"LP_NUM_THREADS": "1", "POLARS_MAX_THREADS": "1"}
    assert process["settings"]["cpu.weight"] == "100"
    registry = read(HERE / "registry.json")
    selected = {r["sha256"] for r in registry.values()}
    assert set(registry) == set(builds) and len(selected) == 1
    installed = selected.pop()
    assert all(
        r["target"] == "by-sha256/" + installed + ".ipynb" for r in registry.values()
    )
    complete = all(h["circuit"]["clean"] for h in measured.values())
    if not complete:
        assert installed == read(SPLIT.parent / "identity.json")["parent"]
    return {
        "ordinary_tests": builds,
        "puzzle_replay": puzzles,
        "profiles": profiled,
        "clean_full_circuit_on_both_hosts": complete,
        "selected_on_both_hosts": installed,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
