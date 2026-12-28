"""Recheck the published comparisons from their individual press records."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

from check_early import REFEREE, audit, successors


HERE = Path(__file__).resolve().parent
MATCH = ("kit_sha256", "seed", "seed_salt", "first_picture", "controls", "date", "browser", "seconds")


def read(name):
    return json.loads((HERE / name).read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def measure(result):
    run, summary = result["original_measure"], result["summary"]
    assert run["steps"] == 149 and run["receipts"] == 148 and summary["camera_frames"] == 596
    assert not run["missing_frames"] and not any(run["failures"].values())
    assert not summary["bad_receipt_frames"] and not summary.get("missing_decisions", run["missing_frames"])
    presses = result["attempts"]
    assert len(presses) == run["actions"]["press_key"] == summary["attempts"]
    verified = [press for press in presses if press["outcome"] == "verified"]
    assert len(verified) == summary["verified"]
    points = sum(press["gain"] for press in verified)
    assert points == summary["merge_points"]
    return points


def compare(trial, pairs, proof_name, freeze_name, slide):
    stamp = read(freeze_name)
    assert digest(HERE / freeze_name) == trial["inputs"]["freeze"]
    assert stamp["notebook"] == trial["notebook"] and stamp["utc"] <= trial["inputs"]["utc"]
    rows = trial["comparison"]["rows"]
    assert stamp["earlier"]["rows"] == rows[:-1]
    assert len({row["seed"] for row in rows}) == len(rows)
    assert rows[-1]["seed"] == trial["inputs"]["seed"]
    proofs = read(proof_name)["runs"]
    for row, proof, (control, name) in zip(rows, proofs, pairs, strict=True):
        path = HERE / name
        challenger = read(name)
        left, right = control["original_measure"], challenger["original_measure"]
        assert all(left[key] == right[key] for key in MATCH)
        assert right["seed"] == row["seed"] and left["notebook"] == row["control"] == stamp["control"]
        assert right["notebook"] == row["notebook"] == trial["notebook"]
        assert digest(path) == row["report_sha256"]
        assert measure(control) == row["control_points"] and measure(challenger) == row["points"]
        for attempt in challenger["attempts"]:
            if attempt["outcome"] == "verified":
                successors(slide, attempt)
        assert audit(path, slide) == proof
        assert not proof["blocked_spawns"] and not proof["early_without_verified_prior"]
        assert proof["unconfirmed_tail_count"] <= 1
        print(name, row["control_points"], row["points"], proof["spawn_checks"], "spawn checks")
    return (all(row["points"] >= row["control_points"] for row in rows)
            and sum(row["points"] for row in rows[:-1]) > sum(row["control_points"] for row in rows[:-1]))


def main():
    referee = HERE.parent / "animated-number-merge/check.py"
    assert digest(referee) == REFEREE
    slide = run_path(str(referee))["slide"]
    results = read("results.json")
    first = read("../settled-slides/before.json")
    second = read("../settled-slides/fresh.json")["control"]
    initial = [(first, "first.json"), (second, "second.json"), (read("fresh-control.json"), "fresh.json")]
    assert not compare(results, initial, "first-audit.json", "freeze.json", slide)
    assert not results["comparison"]["qualified"]
    revised = [(first, "revised-first.json"), (read("second-control.json"), "revised-second.json"),
               (read("third-control.json"), "revised-third.json"), (read("fourth-control.json"), "fourth.json")]
    assert [measure(control) for control, _ in revised[:3]] == [452, 420, 464]
    trial = results["revision"]
    passed = compare(trial, revised, "audit2.json", "freeze2.json", slide)
    assert passed == trial["comparison"]["qualified"]
    if passed:
        assert read("stock.json")["passed"]
        hosted = read("hosted.json")
        assert hosted["release_notebook"] == trial["notebook"] and hosted["status"] == "COMPLETE"
        assert results["candidate"] == trial["notebook"]
    else:
        assert results["candidate"] == first["original_measure"]["notebook"]
    print("Revision qualified", passed)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Verification requires Python assertions")
    main()
