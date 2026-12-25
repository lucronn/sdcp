"""Recompute the original miss and the registered rematches using organizer receipts."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

from circuits import BENCH, CANDIDATE, HERE, ORDER, SELECTED, digest, read

ROSTER = run_path(str(BENCH / "crate-pushing/goal-check/roster.py"))


def load_archive(path, study, report):
    pin = read(study / "release.json")["notebook"]
    with TemporaryDirectory() as folder, tarfile.open(path) as archive:
        archive.extractall(folder, filter="data")
        games = ROSTER["read_circuit"](Path(folder) / "current", pin)
    details = {}
    for game, (rows, score) in games.items():
        details[game] = dict(turns=score["turns"], score=score["value"], unit=score["unit"],
                             outside_recorded_span=sorted(f for f in range(4,600,4) if f < min(rows) or f > max(rows)),
                             budget=report(list(rows.values())))
    return games, dict(archive=digest(path), notebook=pin, games=details)


def originals(selected, candidate, report):
    original = {}
    games = {}
    for role, path, study in (("selected",selected,SELECTED), ("candidate",candidate,CANDIDATE)):
        assert digest(path) == read(study / "archives.json")["mac-stock.tar.gz"]["sha256"]
        games[role], original[role] = load_archive(path, study, report)
    score = ROSTER["compare_circuits"](games["selected"], games["candidate"])
    assert score == read(CANDIDATE / "mac-stock.json")["games"]
    before, after = [games[role]["blarglike"][0] for role in ("selected","candidate")]
    assert all(before[f]["image_sha256"] == after[f]["image_sha256"] and
               (before[f]["tool"],before[f]["params"]) == (after[f]["tool"],after[f]["params"]) for f in range(4,152,4))
    assert 152 in before and 152 not in after and before[156]["image_sha256"] != after[156]["image_sha256"]
    first = {}
    for role, rows in (("selected",before), ("candidate",after)):
        first[role] = {str(f): {k: rows[f][k] for k in ("image_sha256","tool","params","relay_ms")}
                       for f in (148,152,156) if f in rows}
    return games["selected"], dict(original=original, comparison=score, first_gap=first)


def first_difference(left, right):
    result = {}
    for game in left:
        before, after = left[game][0], right[game][0]
        for frame in sorted(before.keys() | after.keys()):
            x, y = before.get(frame), after.get(frame)
            if x is None or y is None:
                result[game] = dict(frame=frame, absent="left" if x is None else "right")
                break
            same_picture = x["image_sha256"] == y["image_sha256"]
            same_control = (x["tool"], x["params"]) == (y["tool"], y["params"])
            if not (same_picture and same_control):
                result[game] = dict(frame=frame, same_picture=same_picture, same_control=same_control)
                break
    return result


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def main(args):
    sys.path.insert(0, str(args.practice))
    from practice_gap_clocks import missed_decision_budget
    reference, original = originals(args.selected, args.candidate, missed_decision_budget)
    write(args.out / "original.json", original)
    if args.runs is None:
        return
    machine = read(args.runs / "machine.json")
    assert machine["order"] == [name for name, _ in ORDER] and machine["kit"] == read(
        BENCH / "submission-output/public-roster/hosted-linux/inputs.json")["commit"]
    data, games, compared, differences = {}, {}, {}, {}
    for name, study in ORDER:
        games[name], data[name] = load_archive(args.runs / (name + ".tar.gz"), study, missed_decision_budget)
        compared["reference-to-" + name] = ROSTER["compare_circuits"](reference, games[name])
        differences["reference-to-" + name] = first_difference(reference, games[name])
    for pair in ("a","b"):
        left, right = games[pair + "-selected"], games[pair + "-candidate"]
        compared["pair-" + pair] = ROSTER["compare_circuits"](left, right)
        differences["pair-" + pair] = first_difference(left, right)
    hits = {name: sum(g["qualifies"] for g in result.values()) for name,result in compared.items()}
    previous = run_path(str(CANDIDATE / "qualify.py"))["qualification"]()
    assert previous == read(CANDIDATE / "qualification.json")
    other_checks = {k:v for k,v in previous["checks"].items() if k != "mac_stock"}
    qualifies = all(other_checks.values()) and all(n == 4 for n in hits.values())
    write(args.out / "results.json", dict(machine=machine, runs=data, comparisons=compared, first_difference=differences, passed_games=hits,
                                         earlier_independent_checks=other_checks, eligible=qualifies))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("selected","candidate","practice","out"):
        cli.add_argument(name, type=lambda v: Path(v).resolve())
    cli.add_argument("--runs", type=lambda v: Path(v).resolve())
    main(cli.parse_args())
