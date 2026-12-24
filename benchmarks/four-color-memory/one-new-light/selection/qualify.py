"""Reconcile the two Ubuntu cameras with the Mac study and the exact hosted saves."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BENCH = STUDY.parents[1]
sys.path[:0] = [
    str(STUDY),
    str(BENCH / "submission-output/public-roster/hosted-linux"),
    str(BENCH / "submission-output/kaggle-save"),
]
from qualification import circuit, verify_saves
from receipt_timing import timing
from recheck_circuit import compare as compare_returned
from recheck_circuit import verify_notebooks
from report import report
from roster import compare_circuits, read_circuit
from run_save import check_output
from score import read, read_game, score


def linux_memory(root, case, labels, mac):
    setup = root / "linux-setup" / case
    host = read(setup / "host.json")
    assert host["platform"].startswith("Linux-")
    order = ["trial", "release"] if case == "fresh" else ["release", "trial"]
    first, second = host["schedule"]
    assert [first["role"], second["role"]] == order
    assert first["start_ns"] < first["end_ns"] <= second["start_ns"] < second["end_ns"]
    sdk = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")
    runs = {}
    for role, manifest in (
        ("release", STUDY / "release.json"),
        ("trial", HERE / "release.json"),
    ):
        stage = read(setup / (role + "-stage.json"))
        release = read(manifest)
        assert stage["sdk_commit"] == sdk["commit"] and stage["verified_files"] == len(
            sdk["files"]
        )
        assert all(release[k] == stage[k] for k in ("source", "agent", "notebook"))
        row = score(root / "linux-games" / f"{case}-{role}", labels[case], role)
        assert (
            row["notebook"] == release["notebook"] and row["seed"] == mac[role]["seed"]
        )
        runs[role] = row
    assert runs["release"]["opening"] == runs["trial"]["opening"]
    return runs


def compare_camera_and_clicks(root, case, mac, linux):
    def clicks(result):
        return {
            (rnd["level"], i): c
            for rnd in result["rounds"]
            for i, c in enumerate(rnd["clicks"], 1)
        }

    left = clicks(mac)
    right = clicks(linux)
    left_frames, left_turns, _ = read_game(root / "mac-games" / (case + "-trial"))
    right_frames, right_turns, _ = read_game(root / "linux-games" / (case + "-trial"))
    shared = sorted(left.keys() & right.keys())
    examples = [
        {
            "level": k[0],
            "ordinal": k[1],
            "pad": left[k]["pad"],
            "mac": left[k]["point"],
            "linux": right[k]["point"],
        }
        for k in shared
        if left[k]["pad"] == right[k]["pad"] and left[k]["point"] != right[k]["point"]
    ]
    return {
        "camera_frames": len(left_frames),
        "identical_camera_frames": sum(
            a == b for a, b in zip(left_frames, right_frames, strict=True)
        ),
        "decisions": len(left_turns),
        "identical_requests": sum(
            (a["tool"], a["params"]) == (b["tool"], b["params"])
            for a, b in zip(left_turns, right_turns, strict=True)
        ),
        "accepted_clicks_mac": len(left),
        "accepted_clicks_linux": len(right),
        "aligned_clicks": len(shared),
        "same_pad": sum(left[k]["pad"] == right[k]["pad"] for k in shared),
        "same_pad_different_point": len(examples),
        "example": examples[0] if examples else None,
    }


def qualify(root, notebook):
    mac_games = report(root / "mac-games")
    assert mac_games == read(STUDY / "results.json")
    previous, candidate = read(STUDY / "release.json"), read(HERE / "release.json")
    package = read(STUDY / "package.json")
    assert (
        sha256(notebook.read_bytes()).hexdigest()
        == candidate["notebook"]
        == package["notebook"]
    )
    labels = read(HERE / "linux-headings.json")
    comparisons = {
        case: linux_memory(root, case, labels, mac_games["cases"][case])
        for case in ("fresh", "transfer")
    }
    mac = root / "mac-stock"
    mac_stock = compare_circuits(
        read_circuit(mac / "selected", previous["notebook"]),
        read_circuit(mac / "experimental", candidate["notebook"]),
    )
    assert mac_stock == read(mac / "stock-comparison.json")["games"]
    linux_stock = circuit(root / "linux-stock", previous, candidate)
    layouts = verify_saves(
        root / "linux-stock/candidate/saves",
        candidate,
        notebook,
        package["native_helpers"],
    )
    hosted = read(root / "kaggle/hosted.json")
    assert hosted["status"] == "COMPLETE" and hosted["is_private"] is True
    assert not any(hosted[x] for x in ("enable_internet", "enable_gpu", "enable_tpu"))
    assert hosted["competition_sources"] == ["generalist-gaming-agent"]
    assert check_output(root / "kaggle/submission.parquet") == hosted["output"]
    verify_notebooks(notebook, None, package, hosted)
    returned = compare_returned(
        package, hosted, mac / "experimental", root / "kaggle/returned-records"
    )
    assert returned == read(root / "kaggle/comparison.json")
    wheel = mac_games["wheel"]
    qualifies = (
        mac_games["three_round_minimum_met_on_both_boards"]
        and wheel["matching_controls"] == wheel["compared_decisions"]
        and wheel["matching_camera_frames"] == wheel["compared_frames"]
        and wheel["final_picture_matches"]
        and all(
            pair["trial"]["completed"] >= 3
            and pair["trial"]["completed"] > pair["release"]["completed"]
            and all(row["matched"] for row in pair["trial"]["rounds"])
            for pair in comparisons.values()
        )
        and all(
            game["qualifies"]
            for stock in (mac_stock, linux_stock)
            for game in stock.values()
        )
    )
    return {
        "qualified": qualifies,
        "linux_games": comparisons,
        "earlier_full_sequence": wheel,
        "between_hosts": {
            case: compare_camera_and_clicks(
                root, case, mac_games["cases"][case]["trial"], pair["trial"]
            )
            for case, pair in comparisons.items()
        },
        "mac_stock": mac_stock,
        "linux_stock": linux_stock,
        "save_layouts": layouts,
        "kaggle_returned": returned,
        "kaggle_exact_timing_match": all(
            game["qualifies"] for game in returned.values()
        ),
        "receipt_timing": timing(root, candidate["notebook"], hosted),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("notebook", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    measured = qualify(args.evidence, args.notebook)
    target = HERE / "qualification.json"
    if args.write:
        target.write_text(json.dumps(measured, indent=2) + "\n")
    else:
        assert measured == read(target)
    print("Qualified:", measured["qualified"])
    if not measured["qualified"]:
        raise SystemExit(
            "The measured practice or compatibility thresholds were missed."
        )
