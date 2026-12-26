"""Play two frozen participants on a registered board and audit their original cameras."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from runpy import run_path
from statistics import median

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from experiment import export, measure, play, read, save
from native import stage_players, stage_upstream
from recount import camera_coverage

CASES = {
    "development": (4, 4, 631784, "gap", 90),
    "fresh-a": (4, 4, 735419, "tile", 90),
    "fresh-b": (4, 4, 982643, "gap", 90),
}


def score(live, case, kit, selected_source, folder):
    report = measure(live, case, kit, selected_source, folder, cases=CASES, study=HERE)
    for role, row in report["runs"].items():
        game = live / f"{case}-{role}" / "game"
        turns = [
            json.loads(line)
            for line in (game / "turns.jsonl").read_bytes().splitlines()
        ]
        camera = camera_coverage(game)
        row["coverage"] = camera
        row["opening_frames"] = [turn["frame"] for turn in turns[:3]]
        row["relay_ms"] = {
            "first": turns[0]["relay_ms"],
            "median": median(t["relay_ms"] for t in turns),
            "maximum": max(t["relay_ms"] for t in turns),
        }
        row["complete"] = (
            row["clean_clock"]
            and camera["decisions"] == 449
            and camera["recent"] == 1796
            and camera["unique_frames"] == 1796
            and not camera["missing_camera_frames"]
            and not any(
                row[k]
                for k in (
                    "faults",
                    "dropped",
                    "refused",
                    "changed_after_win",
                    "unreadable_after_win",
                )
            )
            and row["clean_observed_receipts"] == 448
            and row["won_s"] is not None
            and row["consecutive_solved_readings"] >= 2
            and row["final"] == [*range(1, 16), 0]
        )
    report["passed"] = report["identical_opening"] and all(
        row["complete"] for row in report["runs"].values()
    )
    save(folder / "result.json", report)
    return report


def run(root, case, selected, trial, kit, evidence, upstream, native):
    if case == "stock":
        script = BENCH / "unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py"
        subprocess.run(
            [
                sys.executable,
                script,
                root / "stock",
                "--kit",
                kit,
                "--candidate",
                trial,
                "--expected-notebook",
                read(HERE / "builds.json")["trial"]["notebook"],
                *(["--saves"] if native else []),
            ],
            check=True,
        )
        host = "ubuntu" if native else "mac"
        pack = run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"]
        pack(root / "stock/records", evidence / (host + "-stock.tar.gz"))
        return
    live = root / "games"
    order = ("trial", "selected") if case == "fresh-a" else ("selected", "trial")
    for role in (*order, "reference"):
        play(
            live,
            upstream,
            kit,
            trial if role == "trial" else selected,
            case,
            role,
            cases=CASES,
            study=HERE,
        )
    export(live, case, evidence / (case + ".tar.gz"))
    report = score(live, case, kit, selected / "installed", evidence / case)
    print(
        case,
        {
            k: (v["confirmed_swaps"], v["won_s"], v["turns"])
            for k, v in report["runs"].items()
        },
        report["passed"],
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=[*CASES, "stock"])
    for key in ("kit", "selected", "trial", "upstream"):
        parser.add_argument("--" + key, type=Path)
    a = parser.parse_args()
    root = a.root.resolve()
    root.mkdir(parents=True, exist_ok=False)
    if a.selected:
        if not (a.kit and a.trial and (a.case == "stock" or a.upstream)):
            parser.error("Pass both participants, the organizer and the upstream game.")
        selected, trial, kit, evidence = (
            a.selected.resolve(),
            a.trial.resolve(),
            a.kit.resolve(),
            root / "evidence",
        )
        evidence.mkdir()
    else:
        selected, trial, kit, evidence = stage_players(
            root, HERE, "test_column_first.py"
        )
    upstream = (
        a.upstream.resolve()
        if a.upstream
        else (stage_upstream(root) if a.case != "stock" else None)
    )
    run(root, a.case, selected, trial, kit, evidence, upstream, not a.selected)
