"""Reconcile the prospective external trials, both builds, and all four-game attempts."""
import json
from pathlib import Path
import sys

from check_games import check as check_external

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_practice import check as check_practice, check_games as check_ordinary
from compare_practice import compare


def results_on_host(host, external):
    previous = HERE.parent.parent / "maze-next-refill"
    baseline = previous / "linux-control" if host == "linux" else HERE / "selected-mac"
    reference = check_ordinary(baseline, previous / "identity.json", "selected")
    attempts = []
    for index, tag in enumerate((host + "-circuit", host + "-repeat")):
        folder = HERE / tag
        if index:
            early = attempts[0]
            repeat_expected = external and early["missing"] > 0 and early["invalid_actions"] == 0
            if not repeat_expected:
                assert not folder.exists()
                break
        tested = check_practice(folder, HERE / "identity.json")
        assert tested == json.loads((folder / "results.json").read_bytes())
        circuit = tested["games"]
        original = compare(baseline, folder)
        ids = json.loads((HERE.parent / "identity.json").read_bytes())
        assert original["selected_notebook"] == ids["parent"]
        games = {}
        invalid = 0
        for name, g in circuit["games"].items():
            counts = ("errors", "refused", "dropped", "official_errors", "official_drops", "replaced")
            invalid += sum(g[k] for k in counts)
            old = reference["games"][name]
            assert (g["seed"], g["unit"]) == (old["seed"], old["unit"])
            games[name] = {
                "selected_value": old["value"], "trial_value": g["value"], "unit": g["unit"],
                "selected_turns": old["delivered"], "trial_turns": g["delivered"],
                "same_pictures": original["games"][name]["same_game_picture"],
                "same_moves_on_same_pictures": original["games"][name]["same_control_on_same_picture"],
            }
        attempts.append({"folder": tag, "clean": circuit["clean"], "delivered": circuit["delivered"],
                         "missing": circuit["scheduled"] - circuit["delivered"],
                         "invalid_actions": invalid, "games": games})
    return attempts


def qualify():
    trial = json.loads((HERE / "identity.json").read_bytes())
    runs = check_external()
    fresh = all(runs[k]["met_target"] for k in ("fresh5fixed", "fresh5random"))
    builds = {host: json.loads((HERE / (host + "-build.json")).read_bytes()) for host in ("mac", "linux")}
    assert all(b["candidate"] == trial["candidate"] and b["helper"] == trial["module"] for b in builds.values())
    for key in ("ordinary_builder", "suite_manifest_sha256", "tests_passed", "suite_files"):
        assert builds["mac"][key] == builds["linux"][key]
    assert builds["mac"]["tests_passed"] > 0
    hosts = {host: results_on_host(host, fresh) for host in builds}
    clean = all(any(attempt["clean"] for attempt in series) for series in hosts.values())
    registry = json.loads((HERE / "registry.json").read_bytes())
    assert set(registry) == set(hosts)
    original = json.loads((HERE.parent / "identity.json").read_bytes())["parent"]
    selected = {value["sha256"] for value in registry.values()}
    assert len(selected) == 1
    selected = selected.pop()
    assert all(row["target"] == f"by-sha256/{selected}.ipynb" and row["bytes"] > 0 for row in registry.values())
    if not clean:
        assert selected == original
    return {"notebook": trial["candidate"], "fresh_external_boards_completed": fresh,
            "ordinary_tests_per_host": builds["mac"]["tests_passed"], "hosts": hosts,
            "clean_four_game_practice_on_each_host": clean, "selected_on_both_hosts": selected}


if __name__ == "__main__":
    print(json.dumps(qualify(), indent=2))
