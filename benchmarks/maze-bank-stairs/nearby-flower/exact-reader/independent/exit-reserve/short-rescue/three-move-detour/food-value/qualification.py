"""Reconcile the registered maze qualification, both Linux save layouts and the stock SDK rerun."""
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[7]


def read(path):
    return json.loads(path.read_bytes())


def save_modes():
    folder = HERE / "save-modes"
    entry_check = run_path(str(BENCHMARKS / "submission-output/current-trail/check_entry.py"))
    notebook, modes, provenance = entry_check["entry_modes"](
        folder, HERE, identity_file="release-identity.json", include_participant=False)
    return dict(notebook=notebook["sha256"], modes=modes, harness=provenance["harness_commit"])


def stock_call():
    folder = HERE / "save-modes"
    entry_check = run_path(str(BENCHMARKS / "submission-output/current-trail/check_entry.py"))
    notebook, modes, provenance = entry_check["entry_modes"](folder, HERE, identity_file="release-identity.json")
    assert read(folder / "gateway/result.json") == {"Succeeded": True}
    details = read(folder / "gateway/gga_run_details.json")
    episode, = details["per_game_results"]
    assert episode["game_id"] == "blarglike" and episode["elapsed_s"] == 6
    assert episode["steps"] == episode["cadence_stats"]["replies"] > 0
    assert episode["action_errors"] == episode["dropped"] == episode["cadence_stats"]["refused"] == 0
    score = entry_check["audit_file"](folder / "gateway/submission.parquet")
    row, = score["rows"]
    assert score["kind"] == "game_rows" and row["game_id"] == "blarglike" and row["episode_status"] == "ok"
    health = run_path(str(BENCHMARKS / "submission-output/submission_output.py"))["participant_health"](
        folder / "participant/process.log")
    assert health["clean"] and episode["render_stats"]["wall_capped_s"] is None
    return dict(notebook=notebook["sha256"], modes=modes, game=episode["game_id"],
                seconds=episode["elapsed_s"], replies=episode["steps"], harness=provenance["harness_commit"])


def decision():
    frozen = read(HERE / "identity.json")
    ids, _ = run_path(str(HERE / "independent.py"))["registration"]()
    assert ids["candidate"] == frozen["candidate"] and ids["candidate_agent"] == frozen["agent_sha256"]
    circuits = read(HERE / "circuits.json")
    known = read(HERE / "results.json")
    assert circuits["notebook"] == known["notebooks"]["priced"] == ids["candidate"]
    assert circuits["installed"] == ids["parent"]
    criteria = dict(eight_recorded_routes=known["eligible_for_live_qualification"],
                    four_game_circuits=circuits["passed"] and circuits["scheduled"] == circuits["delivered"] == 2384)
    gates = read(HERE / "linux-gates.json")
    criteria["six_kvm_gates"] = (gates["profile"] == "kvm"
                                 and [x["script"] for x in gates["gates"]] == [f"tests/verify_phase_{n}.sh" for n in range(1, 7)]
                                 and all(x["exit"] == 0 and len(x["manifest_sha256"]) == 64 for x in gates["gates"]))
    hosts = {}
    for host in ("mac", "linux"):
        build = read(HERE / f"{host}-suite.json")
        historical = read(HERE / f"{host}-historical.json")
        assert build["notebook"] == historical["notebook"] == ids["candidate"]
        assert build["agent"] == historical["agent"] == ids["candidate_agent"]
        count = build["passed_tests"]
        boundary = (HERE / f"{host}-charge-tests.txt").read_text().splitlines()
        checked = {line.split()[0] for line in boundary if line.endswith(" ... ok")}
        assert boundary[-1] == "OK" and checked == {"test_charge_window", "test_score_factors"}
        criteria[host + "_build_and_tests"] = (
            build["builder_matches"] and len(build["native"]) == 6 and count == 370 and len(historical["passed"]) == 3)
        hosts[host] = dict(tests=count + len(historical["passed"]) + len(checked), generalist_tests=count,
                           historical_tests=len(historical["passed"]), charge_tests=len(checked),
                           all_game_turns=[sum(game["delivered"] for game in circuits["hosts"][host][mode]["games"].values())
                                           for mode in ("ordinary", "profiled")])
    for name in ("april-11", "june-08"):
        game = read(HERE / (name + ".json"))
        assert game["notebook"] == ids["candidate"]
        criteria[name] = game["passed"] and game["matched_pictures_and_actions"] == 2999
    scores = {}
    for name in ("december-11", "june-19", "december-holdout"):
        pair = read(HERE / (name + ".json"))
        jobs = [read(HERE / f"{name}-{role}.job.json") for role in ("parent", "candidate")]
        assert [job["notebook"] for job in jobs] == [ids["parent"], ids["candidate"]]
        assert all(j["exit"] == 0 and j["date"] == pair["day"] for j in jobs)
        if name == "december-holdout":
            assert pair["day"] == "2026-12-21" and pair["first"] == "selected" and jobs[0]["end_ns"] <= jobs[1]["start_ns"]
        scores[name] = [pair[role]["peak"]["score"] for role in ("selected", "candidate")]
        criteria[name] = pair["passed"]
    saves = save_modes() if all(criteria.values()) else None
    if saves:
        assert saves["notebook"] == ids["candidate"]
        criteria["both_stock_save_layouts"] = all(saves["modes"][mode]["file"] == "save_placeholder"
                                                  for mode in ("save-competition", "save-dataset"))
    return dict(parent=ids["parent"], candidate=ids["candidate"], criteria=criteria, scores=scores,
                hosts=hosts, saves=saves, selection_supported=bool(saves and all(criteria.values())))


if __name__ == "__main__":
    print(json.dumps(decision(), indent=2))
