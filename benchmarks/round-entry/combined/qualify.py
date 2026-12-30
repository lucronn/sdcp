"""Verify the two players, their twelve-game comparisons and the selected private download."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PARENT = "8edbdfc3343dc2ade77e1a91498a643da58dac0a36c4df555c694dd87c686170"
BUILDS = {
    "control": "ac7c279bc2a277cae9ca8887fea1075529bd6339af469b0a8e203de589f92017",
    "movement": "f17f4bf4ba6b56ab1dee8a21e836619391e1446097bfd1d50cf15f42900a39bf",
}


def read(path):
    return json.loads(path.read_bytes())


def check_build(study, directory, variant):
    parent = read(study / "score-feedback/build.json")
    assert parent["notebook"] == PARENT
    manifest = directory / "build.json"
    assert sha256(manifest.read_bytes()).hexdigest() == BUILDS[variant]
    build = read(manifest)
    assert build["previous"] == PARENT
    assert len(build["files"]) == 34 and parent["files"].keys() == build["files"].keys()
    assert [k for k, v in parent["files"].items() if build["files"][k] != v] == ["agent.py"]
    patch = (study / "tap-response/turn.patch").read_bytes() + (HERE / "counter.patch").read_bytes()
    name = "pair.patch"
    if variant == "movement":
        name = "combined.patch"
        patch += (HERE / "movement.patch").read_bytes()
    assert build["patches"] == parent["patches"] | {name: sha256(patch).hexdigest()}
    assert read(directory / "restore.json") == dict(notebook=build["notebook"], clean=34, overwritten=34, packed=22)
    assert not read(directory / "imports.json")["errors"]
    code = build["files"]["agent.py"]
    for test in ("turn", "rising"):
        assert read(directory / f"{test}-tests.json") == dict(tests=7, agent=code)
    assert read(directory / "movement-tests.json") == dict(tests=5, passed=True, control=variant == "control", agent=code)
    return build


def check_panel(directory, variant, release, notebook):
    report = read(directory / "panel.json")
    assert report["variant"] == variant and report["build"] == BUILDS[variant]
    assert report["notebook"] == notebook and report["release"] == release
    assert report["score_targets_met"] and len(report["games"]) == 12
    totals = report["totals"]
    assert totals["replayed"] == 3588 and totals["pictures"] == 14352 and totals["receipts"] == 3576
    checks = {}
    for name, game in report["games"].items():
        row = game["replay"]
        assert row["matched"] == 299 and sum(game["calls"].values()) == 299
        assert row["latency"]["at_least_200_ms"] == 0 and 0 <= row["latency"]["maximum_ms"] < 200
        assert 0 <= game["live_ms"]["maximum"] < 200
        score = game["scores"]["60"]["points"]
        assert score >= game["parent"]["60"]["points"]
        checks[name] = dict(actions=game["actions_sha256"], requests=row["requests"], points=score)
    assert checks["forfour"]["points"] >= 49 and checks["rolfrg"]["points"] >= 460
    if variant == "movement":
        assert checks["antlion"]["points"] >= 27
    assert totals["maximum_ms"] == max(g["replay"]["latency"]["maximum_ms"] for g in report["games"].values())
    return checks, totals


def earlier(study, folder, build, notebook, *, downloaded=False):
    puzzle = read(folder / "retention.json")
    assert puzzle["notebook"] == notebook and puzzle["passed"] and not puzzle["mismatches"]
    assert puzzle["loaded"]["agent.py"] == build["files"]["agent.py"]
    assert puzzle["matching_actions"] == puzzle["verified_requests"] == 447
    assert all(g["replay_and_validation_ms"]["over_200ms"] == 0 for g in puzzle["games"].values())
    familiar = read(folder / "familiar.json")
    assert familiar["download" if downloaded else "release"] == notebook
    reference = read(study / "score-feedback/familiar.json")
    assert reference["release"] == PARENT == familiar["reference"]
    assert familiar["registration"] == reference["registration"]
    assert familiar["recordings"] == reference["recordings"]
    assert familiar["games"] == 114 and familiar["matched"] == 16986
    assert familiar["confirmed_actions"] == 745 and familiar["maximum"] == 912
    return dict(puzzles=puzzle["matching_actions"], familiar=familiar["matched"])


def check_prior(study, root, build):
    checks = run_path(str(study / "qualification.py"))["checks"](root, build)
    focused = checks.pop("new")
    checks.pop("road")  # Included in the focused receipts.
    code = build["files"]["agent.py"]
    for receipt in sorted((study / "score-feedback").glob("*-tests.json")):
        current = read(root / receipt.name)
        before = read(receipt)
        assert current.get("passed", current.get("successful")) and before["modules"]
        before["modules"] = {key: build["files"][key] for key in before["modules"]}
        assert current == before, receipt.name
        focused += current["tests"]
    assert focused == 733
    checks.update(previous_focused=focused, turn=7, rising=7, movement=5)
    wire = read(root / "serialization.json")
    assert wire["cells"] == 36 and wire["is_private"]
    assert not any(wire["enable_" + k] for k in ("gpu", "tpu", "internet"))
    assert wire["competition_sources"] == ["generalist-gaming-agent"]
    history = read(root / "history.json")
    assert history["loaded"]["agent.py"] == code
    assert all(row["input_timeouts"] == 0 for row in read(root / "stock-comparison.json")["runs"].values())
    audit = read(root / "audit.json")
    before = read(study / "score-feedback/audit.json")
    assert audit["notebook"] == build["notebook"] and audit["modules"] == build["files"]
    assert audit["loaded"]["agent.py"] == code and audit["max_ms"] < 200
    assert audit["totals"] == before["totals"]
    for name, case in before["cases"].items():
        for key, result in case["results"].items():
            assert audit["cases"][name]["results"][key]["matched"] == result["matched"]
    stability = read(root / "stability.json")
    assert stability == dict(read(study / "score-feedback/stability.json"), notebook=build["notebook"])
    checks["wording"] = sum(item["matched"] for item in audit["totals"].values())
    checks["jpeg_changes"] = stability["changed"]
    return checks


def verify(benchmarks, root, control, returned):
    study = benchmarks / "round-entry"
    pair = check_build(study, control, "control")
    build = check_build(study, root, "movement")
    candidate = build["notebook"]
    baseline, control_totals = check_panel(control, "control", pair["notebook"], pair["notebook"])
    trial, trial_totals = check_panel(root, "movement", candidate, candidate)
    assert baseline.keys() == trial.keys()
    changed = [name for name in trial if baseline[name] != trial[name]]
    assert changed == ["antlion"] and baseline["antlion"]["points"] == 2
    checks = check_prior(study, root, build)
    local = earlier(study, root, build, candidate)
    checks["familiar"] = local["familiar"]
    result = dict(notebook=candidate, agent=build["files"]["agent.py"], checks=checks,
                  control=pair["notebook"], control_totals=control_totals,
                  movement_changed=changed, movement_totals=trial_totals)
    if returned:
        host = read(returned / "hosted.json")
        assert host["release_notebook"] == candidate and host["status"] == "COMPLETE"
        assert host["is_private"] and host["version"] >= 1 and host["source_cells"] == 36
        assert not any(host["enable_" + key] for key in ("internet", "gpu", "tpu"))
        assert host["competition_sources"] == ["generalist-gaming-agent"]
        assert host["output"]["rows"] == [{"game_id": "placeholder", "score": 0.0}]
        assert read(returned / "files.json") == build["files"]
        helpers = sorted(read(root / "retention.json")["native"])
        assert host["compiled_helpers_in_output"] == helpers and len(helpers) == 8
        download = host["returned_sha256"]
        assert earlier(study, returned, build, download, downloaded=True) == local
        restored, totals = check_panel(returned, "movement", candidate, download)
        assert restored == trial
        result["kaggle"] = dict(download=download, modules=len(build["files"]), helpers=len(helpers),
                                panel=totals, matched=sum(local.values()) + totals["replayed"], **local)
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "root", "control"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--returned", type=Path)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(verify(**vars(args)), indent=2, allow_nan=False))
