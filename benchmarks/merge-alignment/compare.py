"""Check the two interleaved pairs and the fourth browser board against the pinned replays."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import sys


PARENT = "387110f64ef7132929f61b52efeacd7604affcaa49d54579e28fd2eec8c18188"
TRIAL = "aed52b7748489191d4bcdafab4c85e35f71b2f87e7722a3ee3314375e419e84f"


def read(path):
    return json.loads(path.read_bytes())


def compare(root):
    builds = {"a": PARENT, "b": TRIAL}
    rows = {key: read(root / f"run-{key}.json") for key in ("a1", "b1", "b2", "a2")}
    reference = rows["a1"]
    totals = {}
    for label, data in rows.items():
        assert data["notebook"] == builds[label[0]] and not data["calls"]
        for attr in ("platform", "helpers", "columns", "python", "pillow"):
            assert data[attr] == reference[attr]
        assert len(data["games"]) == 8
        samples = []
        for game, control in zip(data["games"], reference["games"], strict=True):
            for key in ("name", "decisions", "seed", "result", "replies", "gaps"):
                assert game[key] == control[key]
            assert [t[0] for t in game["timings"]] == [t[0] for t in control["timings"]]
            samples.extend(t[1] for t in game["timings"])
        assert len(samples) == 1189 and min(samples) > 0
        totals[label] = dict(cpu_ns=sum(samples), median_cpu_ns=median(samples), decisions=len(samples))
    cpu = {side: sum(v["cpu_ns"] for k, v in totals.items() if k[0] == side) for side in builds}
    return dict(parent=PARENT, trial=TRIAL, runs=totals, percent_change=round(100 * (cpu["b"] / cpu["a"] - 1), 3),
                passed=cpu["b"] <= 1.10 * cpu["a"])


def browser(benchmarks, folder):
    sys.path.insert(0, str(benchmarks / "merge-timing"))
    import live
    source = benchmarks / "merge-motion"
    earlier = json.loads(live.verified(source / "fourth.json", live.FOURTH))["original_measure"]
    settings = {key: earlier[key] for key in live.MATCH}
    assert settings["seed"] == 3103923284
    live.verified(source / "check_early.py", live.EARLY)
    early = run_path(str(source / "check_early.py"))
    referee = benchmarks / "animated-number-merge/check.py"
    live.verified(referee, early["REFEREE"])
    result, _ = live.measure(folder, TRIAL, settings, early, run_path(str(referee)))
    known = read(benchmarks / "merge-timing/live.json")["runs"]["b1"]
    result["matches_prior_camera_and_actions"] = (
        result["pictures_and_controls_sha256"] == known["pictures_and_controls_sha256"])
    result["passed"] = (result["eligible"] and result["summary"]["merge_points"] >= 788
                        and result["full_coverage"] and not result["action_errors"])
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("cpu", "browser"))
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = compare(args.root) if args.mode == "cpu" else browser(args.benchmarks, args.root)
    with args.output.open("x") as dest:
        print(json.dumps(result, indent=2), file=dest)
    print(result.get("percent_change", result.get("summary")), result["passed"])
    if not result["passed"]:
        raise SystemExit(1)
