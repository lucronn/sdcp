"""Apply the published first-attempt gates to the original game and organizer receipts."""

import gzip
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from check_practice import check as practice, check_games as selected_circuit  # noqa: E402
from compare_practice import compare  # noqa: E402


def read(path):
    return json.loads(path.read_bytes())


def on_host(host, identity):
    previous = ROOT.parent / "maze-next-refill"
    baseline = (
        previous / "linux-control"
        if host == "linux"
        else ROOT / "split-grid-lines/selected-mac"
    )
    reference = selected_circuit(baseline, previous / "identity.json", "selected")
    folder = HERE / (host + "-circuit")
    timed = practice(folder, HERE / "identity.json")
    assert timed == read(folder / "results.json")
    circuit = timed["games"]
    compared = compare(baseline, folder)
    assert compared["selected_notebook"] == read(previous / "identity.json")["selected"]
    assert compared["trial_notebook"] == identity["candidate"]
    results = {}
    for name, game in circuit["games"].items():
        old = reference["games"][name]
        assert (game["seed"], game["unit"], game["lower_bound"]) == (
            old["seed"],
            old["unit"],
            old["lower_bound"],
        )
        overlap = compared["games"][name]
        results[name] = {
            "selected_value": old["value"],
            "trial_value": game["value"],
            "unit": game["unit"],
            "lower_bound": game["lower_bound"],
            "selected_turns": old["delivered"],
            "trial_turns": game["delivered"],
            "same_pictures": overlap["same_game_picture"],
            "same_controls_on_same_pictures": overlap["same_control_on_same_picture"],
        }
    assert circuit["scheduled"] == 596
    return {
        "delivered": circuit["delivered"],
        "scheduled": circuit["scheduled"],
        "clean": circuit["clean"],
        "meets_previous_game_outcomes": all(
            r["trial_value"] >= r["selected_value"] for r in results.values()
        ),
        "games": results,
        "missed": timed["timed_gaps"],
    }


def qualify():
    identity = read(HERE / "identity.json")
    external = json.loads(
        subprocess.check_output([sys.executable, str(HERE / "check_games.py")])
    )
    assert external == read(HERE / "results.json")
    runs, pairs = external["runs"], external["paired_boards"]
    trial = [r for r in runs.values() if r["role"] == "candidate"]
    assert len(trial) == 4
    forecasts = [r["calibrated_first_clicks"] for r in trial]
    count = sum(f["forecasts"] for f in forecasts)
    agreed = sum(f["at_next_input_or_final_crop"] for f in forecasts)
    missing = sum(f["missing_boundary_picture"] for f in forecasts)
    fresh = [pairs["new-" + k] for k in ("fixed", "random")]
    compared_fresh = all(
        isinstance(p["parent_moves"], int) and isinstance(p["trial_moves"], int)
        for p in fresh
    )
    gates = {
        "four_primary_trial_boards_completed": all(
            r["completed"] is True for r in trial
        ),
        "both_repeat_scores_lower": all(
            runs["repeat-" + k]["completed"]
            and pairs["repeat-" + k]["trial_moves"]
            < pairs["repeat-" + k]["parent_moves"]
            for k in ("fixed", "random")
        ),
        "both_fresh_comparisons_available": compared_fresh,
        "fewer_moves_across_both_fresh_boards": (
            sum(p["trial_moves"] for p in fresh) < sum(p["parent_moves"] for p in fresh)
        )
        if compared_fresh
        else None,
        "all_calibrated_first_clicks_verified_at_boundary": count > 0
        and agreed == count,
    }
    hosts = {h: on_host(h, identity) for h in ("mac", "linux")}
    with gzip.open(HERE / "linux-circuit/circuit.json.gz") as source:
        linux = json.load(source)
    first, last = (
        linux["games"][linux["order"][i]]["turns"][i]["gateway_clock"] for i in (0, -1)
    )
    last_external = read(HERE / "new-random-parent/job.json")["end_ns"]
    recovery_start = read(HERE / "recovery-random/job.json")["start_ns"]
    assert last_external < first["request_start_ns"] < last["reply_ns"] < recovery_start
    gates["clean_organizer_circuits"] = all(
        h["clean"] and h["delivered"] == 596 for h in hosts.values()
    )
    gates["both_hosts_met_prior_game_outcomes"] = all(
        h["meets_previous_game_outcomes"] for h in hosts.values()
    )
    builds = [read(HERE / (host + "-build.json")) for host in hosts]
    for b in builds:
        assert (b["candidate"], b["helper"]) == (
            identity["candidate"],
            identity["module"],
        )
    for key in (
        "ordinary_builder",
        "suite_manifest_sha256",
        "tests_passed",
        "suite_files",
    ):
        assert builds[0][key] == builds[1][key]
    eligible = all(v is True for v in gates.values())
    selected = (
        identity["candidate"] if eligible else read(ROOT / "identity.json")["parent"]
    )
    registry = read(HERE / "registry.json")
    assert set(registry) == set(hosts) and all(
        r["sha256"] == selected
        and r["resolved_filename"] == selected + ".ipynb"
        and r["filename"] == "current.ipynb"
        and r["bytes"] > 0
        for r in registry.values()
    )
    return {
        "primary_gates": gates,
        "calibrated_first_clicks": {
            "issued": count,
            "matched_boundary": agreed,
            "different_at_boundary": count - agreed - missing,
            "no_boundary_picture": missing,
            "matched_two_settled_pictures": sum(
                f["matched_twice_before_another_press"] for f in forecasts
            ),
        },
        "build_tests_per_host": builds[0]["tests_passed"],
        "hosts": hosts,
        "eligible": eligible,
        "selected_on_both_hosts": selected,
    }


if __name__ == "__main__":
    print(json.dumps(qualify(), indent=2))
