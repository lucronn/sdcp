"""Score clock and gameplay comparisons against both the paired notebook and the published winner."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

FLAGS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FLAGS))
from results import compare_pair
from geometry import load_reader
from referee import letters, rgb


def read(path):
    return json.loads(path.read_bytes())


def references(study):
    witnesses = study / "headings.json"
    if not witnesses.exists():
        return []
    extra = []
    for witness in read(witnesses):
        data = (study / witness["image"]).read_bytes()
        assert sha256(data).hexdigest() == witness["sha256"]
        tag = {"BOOM! Game Over!": "loss", "YOU WIN!": "win"}[witness["transcription"]]
        extra.append((tag, letters(rgb(data), witness["board_top"])))
    return extra


def report(study, captures, source, trial_source, cases):
    ids = read(study / "builds.json")
    config = read(study / "practice.json")
    previous = read(FLAGS / "results.json")["boards"]
    modules = {}
    for role, folder in (("release", source), ("trial", trial_source)):
        for file, key in (("minefield.py", "module"), ("agent.py", "agent"), ("numbered_tile_fonts.py", "fonts")):
            assert sha256((folder / file).read_bytes()).hexdigest() == ids[role][key]
        load_reader(folder / "numbered_tile_fonts.py", "numbered_tile_fonts")
        modules[role] = load_reader(folder / "minefield.py", "tile_reuse_result_" + role)
    rows = {}
    for case in cases:
        score, _ = compare_pair(case, captures, ids, modules, config["cases"], additional_headings=references(study))
        # The earlier flag study's calibration required its old player to lose.
        # Here the immediate baseline already contains the repaired game policy.
        del score["passes"]
        old, new = (score["players"][k] for k in ("release", "trial"))
        baseline = [old]
        if case in previous:
            selected = previous[case]["players"]["release"]
            assert new["seed"] == selected["seed"] and new["opening"] == selected["opening"]
            baseline.append(selected)
        endings_read = all("unrecognized" not in s["headings"] and s["unknown_pictures"] == 0
                           for s in (old, new))
        no_regression = all(new["final_open"] >= other["final_open"]
                            and (not other["win"] or new["win"])
                            and ("loss" not in new["headings"] or "loss" in other["headings"])
                            for other in baseline)
        score["paired_baseline_clean"] = old["clean"] and old["all_clicks_acknowledged"]
        score["candidate_met_game_requirements"] = bool(
            endings_read and new["clean"] and new["all_clicks_acknowledged"] and no_regression
            and (case not in "abce" or new["win"]))
        rows[case] = score
    return {"boards": rows, "all_reported_game_checks_passed":
            all(r["candidate_met_game_requirements"] for r in rows.values())}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("study", "captures", "source", "candidate"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--cases", required=True)
    args = cli.parse_args()
    assert args.cases and len(set(args.cases)) == len(args.cases)
    print(json.dumps(report(args.study, args.captures, args.source, args.candidate, args.cases), indent=2))
