"""Rebuild the four notebooks, run the predeclared camera replays and compare moves and pixels."""

from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
import platform
from runpy import run_path
import statistics
import subprocess
import sys
import tarfile

from build import BENCH, HERE, build, digest

ROLES = ("release", "first", "second", "tile")
FIELDS = ("cells", "hud", "terrain", "corrections", "action")


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2)+"\n")


def camera(case, cache, work):
    sys.path.insert(0, str(HERE.parent / "kaggle"))
    from reproduce import require_asset

    if case == "nov12":
        tag, member = "maze-visible-charge", "mac200"
        names = ("mac-checks-records.tar.gz", "mac200-decisions.zst")
        pins = read(HERE.parents[1] / "mac-archives.json")
    else:
        tag, member = "maze-last-point-pickup", "trial"
        names = (f"ubuntu-{case}-practice-records.tar.gz", f"ubuntu-{case}-trial-decisions.zst")
        pins = read(HERE.parent / "archives.json")
    bundle, stream = (require_asset(cache, tag, n, pins) for n in names)
    dest = work / ("camera-"+case)
    dest.mkdir()
    with tarfile.open(bundle) as archive:
        for name in ("practice.json", "turns.jsonl.gz"):
            (dest / name).write_bytes(archive.extractfile(member+"/"+name).read())
    (dest / "decisions.zst").symlink_to(stream)
    return dest, {n:pins[n] for n in names}


def compare(control, trial):
    with gzip.open(control / "states.json.gz", "rt") as src:
        a = json.load(src)
    with gzip.open(trial / "states.json.gz", "rt") as src:
        b = json.load(src)
    counts = dict.fromkeys(FIELDS, 0)
    examples = {}
    changed_cells = 0
    for original, candidate in zip(a, b, strict=True):
        if (original["frame"],original["jpeg"],original["recorded"]) != (
                candidate["frame"],candidate["jpeg"],candidate["recorded"]):
            raise ValueError("Input pictures, controls or clocks differed")
        for field in FIELDS:
            if original[field] == candidate[field]:
                continue
            counts[field] += 1
            cells = None
            if field == "cells":
                cells = [[i, x, y] for i,(x,y) in enumerate(zip(original[field],candidate[field],
                         strict=True)) if x != y]
                changed_cells += len(cells)
            if field not in examples:
                item = dict(frame=original["frame"], seconds=original["frame"]/20,
                            jpeg=original["jpeg"], reduced=candidate["reduced"])
                if cells is not None:
                    item["tiles"] = cells
                elif field == "terrain":
                    item["original"] = original[field]
                    item["candidate"] = candidate[field]
                else:
                    item.update(original=original[field], candidate=candidate[field])
                examples[field] = item
    return dict(decisions=len(a), differing_frames=counts, changed_cells=changed_cells,
                first_differences=examples, matched=not any(counts.values()))


def perform(root, cache, kit, archive, case):
    root.mkdir(parents=True)
    cache.mkdir(parents=True, exist_ok=True)
    pins = read(HERE / "builds.json")
    roles = ROLES if case == "nov12" else ("release", "tile")
    if kit is None:
        frozen = root / "selected"
        run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"](
            frozen, notebook_release=read(HERE.parent/"candidate.json"), keep_source_archive=True)
        kit, archive = frozen/"kit", frozen/"practice-source.tar.gz"
        stage = read(frozen/"stage.json")
        assert stage["verified_files"] == 102 and stage["game_assets"] == 62
    packs = {}
    for role in roles:
        patch = HERE / (role+".patch") if role != "release" else None
        if patch and digest(patch) != pins[role]["patch"]:
            raise ValueError("Unexpected trial patch")
        packs[role] = root / role
        if build(archive, packs[role], patch) != pins[role]["notebook"]:
            raise ValueError(f"Notebook failed to reproduce: {role}")
    selected, inputs = camera(case, cache, root)
    evidence = root / "evidence"
    evidence.mkdir()
    report = dict(host=platform.platform(), machine=platform.machine(), case=case,
                  inputs=inputs, notebooks={r:pins[r]["notebook"] for r in roles}, rounds=[])
    if case == "nov12":
        subprocess.run([sys.executable,HERE/"pixels.py",packs["tile"]/"source",kit,selected],check=True)
    for n in range(4 if case == "nov12" else 1):
        order = list(roles if n%2==0 else reversed(roles))
        folder = evidence / f"round-{n+1}"
        for role in order:
            entry = packs[role]
            subprocess.run([sys.executable,HERE/"replay.py",entry/"source",kit,selected,
                            entry/"sdcp-contest.ipynb",folder/role],check=True)
        actual = {r:read(folder/r/"run.json") for r in roles}
        if actual["release"]["frames"] != (999 if case=="nov12" else 1199):
            raise ValueError("Reference clock has missing decisions")
        if actual["release"]["matches_recorded_actions"] != actual["release"]["frames"]:
            raise ValueError("The selected notebook did not reproduce the control actions")
        pairs = {r:compare(folder/"release",folder/r) for r in roles if r!="release"}
        report["rounds"].append(dict(order=order, runs=actual, pairs=pairs))
        save(evidence / "result.json",report)
    summaries = {}
    for r in roles:
        records = [b["runs"][r] for b in report["rounds"]]
        summaries[r] = dict(total_ms=statistics.median(i["total_ms"] for i in records),
                            p95_ms=statistics.median(i["p95_ms"] for i in records),
                            decisions=records[0]["frames"], used_reduced=records[0]["used_reduced"],
                            actions=records[0]["matches_recorded_actions"], peak=records[0]["pictured_peak"])
    baseline = summaries["release"]
    for r,v in summaries.items():
        v["cpu_saved_pct"] = 100*(1-v["total_ms"]/baseline["total_ms"])
        v["matched"] = r=="release" or all(b["pairs"][r]["matched"] for b in report["rounds"])
    report["summary"] = summaries
    trial = summaries["tile"]
    report["fidelity_passed"] = trial["matched"] and trial["actions"]==baseline["decisions"]
    report["timing_passed"] = (trial["cpu_saved_pct"]>=10 and trial["p95_ms"]<=baseline["p95_ms"]
                               if case=="nov12" else None)
    save(evidence / "result.json",report)
    print(json.dumps(summaries),flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("cache",type=Path)
    cli.add_argument("case",choices=("nov12","nov16","nov17"))
    cli.add_argument("--kit",type=Path)
    cli.add_argument("--archive",type=Path)
    a=cli.parse_args()
    if bool(a.kit)!=bool(a.archive):cli.error("Pass both --kit and --archive or omit both")
    perform(a.root.resolve(),a.cache.resolve(),a.kit.resolve() if a.kit else None,
            a.archive.resolve() if a.archive else None,a.case)
