"""Verify the pictured outcomes, control receipts and measured callback times for four circuits."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import re
from runpy import run_path
from statistics import median

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parent
PRIOR = TRIAL.parent
CHECKS = run_path(str(PRIOR.parent / "check_circuits.py"))["CHECKS"]
REREAD = run_path(str(HERE / "pictures.py"))["reread"]
GAMES = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")


def read(path):
    return json.loads(path.read_bytes())


def summarize(ns):
    ordered = sorted(ns)
    if not ordered:
        return None
    return dict(median_ms=round(median(ordered) / 1e6, 3),
                p95_ms=round(ordered[ceil(len(ordered) * .95) - 1] / 1e6, 3))


def events(files, game, rows):
    samples = {r["frame"]: r for r in map(json.loads, files[f"games/{game}/decision-timings.jsonl"].splitlines())}
    assert samples.keys() == rows.keys()
    for f, sample in samples.items():
        row = rows[f]
        spans = CHECKS["reply_intervals"](row, sample, row["gateway_clock"]["session"])
        assert spans == sample["intervals"] and sample["agent_thread_cpu_ns"] >= 0
    return samples


def profile(current, old, rows, previous):
    # Match the previous and current screen and action to account for picture reuse.
    fields = ("image_sha256", "tool", "params")
    shared = []
    pictures = {"unchanged": [], "changed": []}
    for frame, row in rows.items():
        prior_frame = frame - row["grid_frames"]
        if prior_frame in rows:
            changed = row["image_sha256"] != rows[prior_frame]["image_sha256"]
            pictures["changed" if changed else "unchanged"].append(current[frame])
        if frame not in previous or prior_frame not in rows or prior_frame not in previous:
            continue
        if all(rows[f][k] == previous[f][k] for f in (prior_frame, frame) for k in fields):
            shared.append(frame)
    samples = current.values()
    return dict(turns=len(current),
                participant_cpu=summarize(e["agent_thread_cpu_ns"] for e in samples),
                participant_wall=summarize(e["agent_wall_ns"] for e in samples),
                other_relay_wall=summarize(e["intervals"]["elapsed_ns"] - e["agent_wall_ns"] for e in samples),
                whole_reply=summarize(e["intervals"]["elapsed_ns"] for e in samples),
                consecutive_pictures={
                    label: dict(turns=len(group), participant_cpu=summarize(e["agent_thread_cpu_ns"] for e in group),
                                whole_reply=summarize(e["intervals"]["elapsed_ns"] for e in group))
                    for label, group in pictures.items()},
                matched_with_previous_trial=dict(
                    turns=len(shared), previous_cpu=summarize(old[f]["agent_thread_cpu_ns"] for f in shared),
                    trial_cpu=summarize(current[f]["agent_thread_cpu_ns"] for f in shared),
                    previous_reply=summarize(old[f]["intervals"]["elapsed_ns"] for f in shared),
                    trial_reply=summarize(current[f]["intervals"]["elapsed_ns"] for f in shared)))


def build(host, ids, installed):
    folder = TRIAL if host == "mac" else HERE
    receipt = read(folder / f"{host}-build.json")
    log = (folder / f"{host}-suite.txt").read_text()
    assert receipt["host"] == host and receipt["active"] == installed and receipt["builder_matches"]
    assert all(receipt[k] == v for k, v in ids.items())
    assert re.findall(r"^Ran (\d+) tests? in ", log, re.MULTILINE) == [str(receipt["tests"])]
    assert re.search(r"^OK\s*\Z", log, re.MULTILINE)
    assert set(receipt["native"]) == set(read(PRIOR / "builds.json")[host]["helpers"])
    return dict(tests=receipt["tests"], helpers=len(receipt["native"]))


def missing_decisions(rows, missing):
    result = []
    for frame in missing:
        before = max((f for f in rows if f < frame), default=None)
        after = min((f for f in rows if f > frame), default=None)
        prior = rows.get(before, {})
        result.append(dict(frame=frame, prior_frame=before, prior_reply_ms=prior.get("relay_ms"),
                           prior_tool=prior.get("tool"), next_frame=after,
                           next_receipt=rows[after]["previous"] if after else None))
    return result


def shared_suite(identity):
    sources = (HERE / "suite-sources.json").read_bytes()
    tests = (HERE / "passed-tests.json").read_bytes()
    names = json.loads(tests)
    assert names == sorted(set(names))
    hosts = {}
    for host, system, arch in (("mac", "Darwin", "arm64"), ("linux", "Linux", "x86_64")):
        receipt = read(HERE / f"{host}-shared-suite.json")
        output = (HERE / host / "shared-suite.txt").read_text()
        assert receipt["system"] == system and receipt["arch"] == arch and receipt["builder_matches"]
        assert receipt["notebook"] == identity["candidate"] and receipt["agent"] == identity["agent_sha256"]
        assert receipt["passed_tests"] == len(names) and receipt["passed_ids_sha256"] == sha256(tests).hexdigest()
        assert re.findall(r"^Ran (\d+) tests in ", output, re.MULTILINE) == [str(len(names))] * 2
        assert re.findall(r"^OK$", output, re.MULTILINE) == ["OK", "OK"]
        assert receipt["source_files"] == len(json.loads(sources)) and receipt["source_manifest_sha256"] == sha256(sources).hexdigest()
        assert sorted(receipt["native"]) == sorted(read(PRIOR / "builds.json")[host]["helpers"])
        hosts[host] = receipt
    assert hosts["mac"]["suite_tools"] == hosts["linux"]["suite_tools"]
    assert hosts["mac"]["organizer_sha256"] == hosts["linux"]["organizer_sha256"]
    assert hosts["mac"]["organizer_files"] == hosts["linux"]["organizer_files"]
    discovery = read(HERE / "linux-test-differences.json")
    additions, removals = (discovery[k] for k in ("passed_current_only", "discovered_historical_only"))
    assert set(additions) <= set(names) and not set(removals).intersection(names)
    assert discovery["current_passed"] == len(names)
    assert discovery["historical_discovered"] == read(HERE / "linux-build.json")["tests"]
    assert len(set(names).difference(additions).union(removals)) == discovery["historical_discovered"]
    historical = (HERE / "historical-tests/test_nearby_flower.py").read_bytes()
    for host, environment in hosts.items():
        report = read(HERE / host / "historical-tests.json")
        assert all(report[k] == environment[k] for k in ("system", "arch", "agent", "notebook"))
        assert report["source_sha256"] == sha256(historical).hexdigest() and report["passed"] == removals
    return dict(tests=len(names), additional_tests_since_linux_snapshot=len(additions),
                historical_only_tests=len(removals), unique_tests_passed_on_both=len(names) + len(removals),
                source_files=len(json.loads(sources)), organizer_files=hosts["mac"]["organizer_files"],
                hosts={host: {k: item[k] for k in ("system", "arch", "python")} for host, item in hosts.items()})


def verify():
    identity = read(TRIAL / "identity.json")
    installed = read(TRIAL / "mac-build.json")["active"]
    ids = dict(candidate=identity["candidate"], candidate_agent=identity["agent_sha256"])
    old_id = read(PRIOR / "identity.json")
    old_ids = dict(candidate=old_id["candidate"], candidate_agent=old_id["agent_sha256"])
    result = dict(notebook=identity["candidate"], installed=installed, hosts={})
    for host in ("mac", "linux"):
        reference, installed_rows = CHECKS["circuit"](CHECKS["ROTATION"] / f"{host}-trial.tar.xz", installed)
        folder = HERE / host
        modes = {}
        last = 0
        _, previous_rows = CHECKS["ordinary_mode"](PRIOR / host, "profiled", old_ids, reference)
        old_files = CHECKS["contents"](PRIOR / host / "profiled.tar.xz")
        for mode in ("ordinary", "profiled"):
            job = read(folder / f"{mode}.job.json")
            assert last < job["start_ns"] < job["end_ns"]
            last = job["end_ns"]
            summary, rows = CHECKS["ordinary_mode"](folder, mode, ids, reference)
            comparison = CHECKS["compare"](installed_rows, rows)
            files = CHECKS["contents"](folder / f"{mode}.tar.xz")
            episodes = {g["game_id"]: g for g in json.loads(files["gga_run_details.json"])["per_game_results"]}
            assert set(rows) == set(GAMES)
            games = {}
            for game in GAMES:
                entry = summary["games"][game]
                episode = episodes[game]
                cadence = episode["cadence_stats"]
                errors = dict(participant=entry["errors"], action=episode["action_errors"],
                              acknowledgements=entry["bad_acknowledgements"],
                              refused_in_ledger=entry["refused"], dropped_in_ledger=entry["dropped"],
                              dropped_in_episode=episode["dropped"],
                              refused=cadence["refused"], replaced=cadence["replaced"], dropped=cadence["dropped"])
                assert entry["clean_controls"] == (not any(errors.values()))
                paired = comparison[game]
                games[game] = dict(outcome=entry["outcome"], reference=entry["selected_outcome"],
                                   pictures=REREAD(game, files, rows[game], entry["outcome"]),
                                   organizer_score=entry["organizer_score"], late_pictures=entry["late_pictures"],
                                   input_timeouts=entry["input_timeouts"],
                                   delivered=entry["turns"], control_errors=errors, clean=entry["clean_controls"],
                                   missing=missing_decisions(rows[game], entry["missing_frames"]),
                                   against_installed=dict(common=paired["common"], same_picture=paired["same_picture"],
                                                          same_action=paired["same_move"],
                                                          same_picture_and_action=paired["same_picture"] - paired["different_move_on_same_picture"],
                                                          installed_only_frames=paired["only_control"],
                                                          trial_only_frames=paired["only_trial"],
                                                          first_picture_difference=paired["first_picture_difference"],
                                                          first_action_difference=paired["first_move_difference"]),
                                   passed=entry["passed"])
                if mode == "profiled":
                    current = events(files, game, rows[game])
                    old = events(old_files, game, previous_rows[game])
                    games[game]["timing"] = profile(current, old, rows[game], previous_rows[game])
                else:
                    assert f"games/{game}/decision-timings.jsonl" not in files
            elapsed = (job["end_ns"] - job["start_ns"]) / 1e9
            modes[mode] = dict(passed=summary["passed"] and job["exit"] == 0,
                               organizer_wall_seconds=round(elapsed, 2), games=games)
        result["hosts"][host] = dict(build=build(host, identity, installed), modes=modes)
    runs = [m for host in result["hosts"].values() for m in host["modes"].values()]
    entries = [g for mode in runs for g in mode["games"].values()]
    suite = shared_suite(identity)
    assert suite["tests"] == result["hosts"]["mac"]["build"]["tests"]
    result.update(scheduled=len(entries) * 149, delivered=sum(g["delivered"] for g in entries),
                  passed=all(m["passed"] for m in runs), shared_suite=suite)
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
