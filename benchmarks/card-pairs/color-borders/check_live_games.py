"""Read the original score file, photographed pairs and four regular games for the trial."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tarfile
from tempfile import TemporaryDirectory

import polars as pl

from measure import check, read


def verdict(study, repo):
    qualification = study / "live"
    identity = read(study / "identity.json")
    archive_report = read(study / "archive-verdict.json")
    parent, trial = identity["parent"], identity["candidate"]
    sys.path.insert(0, str(repo / "benchmarks/practice-score-references/flower-retries"))
    from regular import circuit
    from score import compare
    original = circuit(repo / "benchmarks/maze-last-return/regular.tar.xz", parent)
    current = circuit(qualification / "regular.tar.xz", trial)
    regular = {}
    for game, (rows, score, gateway, seed) in original.items():
        played, observed, written, played_seed = current[game]
        check(seed == played_seed, "Regular game seed differs")
        comparison = compare(rows, played)
        regular[game] = dict(**comparison, frames=len(played), same_score=score == observed,
                             same_gateway=gateway == written, seed=seed)
    card_archive = qualification / "fresh-card-inputs.tar.gz"
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with tarfile.open(card_archive) as bundle:
            bundle.extractall(folder, filter="data")
        experiment = read(folder / "practice.json")
        detail, = read(folder / "gga_run_details.json")["per_game_results"]
        row, = pl.read_parquet(folder / "submission.parquet").to_dicts()
        packets = read(folder / "pictures.json")
        turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
        check(experiment["notebook_sha256"] == trial and experiment["practice_date"] == "2026-11-27" and
              experiment["practice_seed_salt"] == "card-edges-nov27", "Fresh participant or practice board differs")
        check(experiment["seed"] == detail["seed"], "Gateway seed differs")
        check(row == experiment["gateway_row"] and detail["normalized_score"] == row["score"], "Score file differs")
        info = packets[0]["info"]
        check((info["width"], info["height"]) == (840, 700), "Incorrect viewport")
        check(all((p["frame"],p["image"]) == (r["frame"],r["image_sha256"])
                  for p,r in zip(packets, turns, strict=True)), "Picture/decision stream differs")
        images = {p["image"] for p in packets} | {key for p in packets for _,key in p["recent"]}
        for key in images:
            check(sha256((folder / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key, "JPEG differs")
        clock = ([r["frame"] for r in turns] == list(range(4, 1200, 4)) and
                 experiment["game_s"] == detail["elapsed_s"] == 60 and
                 not any(experiment[k] for k in ("agent_errors", "refused", "dropped", "wall_capped_s")))
    rules = runpy.run_path(str(repo / "benchmarks/card-pairs/picture-reuse/align_faces.py"))
    pairs = rules["score"](card_archive, None, True, True, icons=rules["aligned_icons"])
    check(pairs == read(qualification / "pictured-pairs.json"), "Re-read of pictured pairs differs")
    replies = read(qualification / "decision-replays.json")
    matched = all(replies[k] == {"matching_prefix": len(turns), "first_change": None} for k in ("parent", "candidate"))
    thresholds = dict(archived_cpu=archive_report["timings_passed"], fresh_clock=clock,
                      fresh_moves=matched, five_pairs=pairs["pictured_pairs"] == 5,
                      regular=all(v["frames"] == v["matching_prefix"] == 149 and v["same_score"] and v["same_gateway"]
                                  for v in regular.values()))
    qualified = all(thresholds.values())
    if (study / "selection.json").is_file():
        selected = read(study / "selection.json")
        check((selected["parent"], selected["candidate"], selected["passed"]) == (parent, trial, qualified),
              "Selection result differs from the reproduced gates")
        if selected["selected"]:
            check(qualified and selected["after"] == trial, "Selection lacks its full qualification")
            suite = (study / "installed-suite.txt").read_text()
            check("Ran 490 tests" in suite and suite.endswith("OK\n"), "Missing installed source test results")
        else:
            check(selected["before"] == selected["after"], "The installed release changed on a retained selection")
    return dict(candidate=trial, parent=parent, seed=experiment["seed"], fresh_turns=len(turns), fresh_pictures=len(images),
                pictured_pairs=pairs["pictured_pairs"], pair_seconds=[m["seconds"] for m in pairs["matches"]],
                fresh_raw_score=detail["score"], fresh_score_file=row, regular=regular, thresholds=thresholds,
                qualified=qualified)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("repository", type=Path)
    args = parser.parse_args()
    print(json.dumps(verdict(args.study.resolve(), args.repository.resolve()), indent=2))
