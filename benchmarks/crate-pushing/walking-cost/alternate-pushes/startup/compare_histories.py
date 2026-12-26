"""Recheck equal-input decisions and independently score the two original warehouse games."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

from run import BENCH, CRATES, STUDY, lines, read_json, releases
from measure import known_wins


def ledger(path):
    with gzip.open(path,"rt") as source:
        return [json.loads(line) for line in source]


def compare(folder, selected_archive):
    selected = read_json(CRATES/"pictured-movement/archives.json")["ubuntu-boundaries.tar.gz"]
    assert sha256(selected_archive.read_bytes()).hexdigest() == selected["sha256"]
    order = read_json(BENCH/"submission-output/episode-boundaries/schedule.json")
    result = {}
    with TemporaryDirectory() as tmp:
        with tarfile.open(selected_archive) as packed:
            packed.extractall(tmp,filter="data")
        selected_report, = Path(tmp).rglob("results.json")
        assert read_json(selected_report)["release_sha256"] == read_json(CRATES/"pictured-movement/release.json")["notebook"]
        for label, schedule in (("forward",order), ("reverse",order[::-1])):
            count = same = 0
            changes = {}
            for idx, game in enumerate(schedule,1):
                name = f"{label}-{idx:02}.jsonl.gz"
                reference = ledger(selected_report.parent / name)
                old = ledger(folder / "previous" / name)
                new = ledger(folder / "candidate" / name)
                for released, parent, current in zip(reference,old,new,strict=True):
                    assert released[:3] == parent[:3] == current[:3]
                    count += 1
                    same += parent[3] == current[3]
                    if released[3] != current[3]:
                        changes[game] = changes.get(game,0)+1
            result[label] = dict(episodes=len(schedule), decisions=count, same_as_parent=same,
                                 changes_from_selected=changes)
    fixed_camera = {}
    for camera in ("previous","candidate"):
        a,b = (ledger(folder/"153"/(camera+"-"+role+".jsonl.gz")) for role in ("previous","candidate"))
        assert a == b
        fixed_camera[camera] = dict(turns=len(a), matching_live=sum(r[2]==r[3] for r in a))
    games = {}
    audit = run_path(str(CRATES/"score.py"))["audit"]
    for role in ("selected","prepared"):
        root = folder/"warehouse"/role
        row = audit(root,seconds=30,include_history=True,confirm_win_text=known_wins().__contains__)
        turns = lines(root/"turns.jsonl")
        games[role] = dict(notebook=row["notebook"], seed=row["seed"], opening=turns[0]["image_sha256"],
                           presses=sum(t["tool"]=="press_key" for t in turns), win=row["win"],
                           replies=row["replies"], camera_frames=row["frames"],
                           missing_frames=sorted(set(range(4,600,4))-{t["frame"] for t in turns}))
    assert games["selected"]["notebook"] == read_json(CRATES/"pictured-movement/release.json")["notebook"]
    assert games["prepared"]["notebook"] == releases()["candidate"]["notebook"]
    assert all(games["selected"][k]==games["prepared"][k] for k in ("seed","opening"))
    return {"episode_orders":result, "fixed_153_cameras":fixed_camera, "original_warehouse":games}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("supplement", type=Path)
    p.add_argument("selected_boundaries", type=Path)
    p.add_argument("--write", type=Path)
    args = p.parse_args()
    with TemporaryDirectory() as tmp:
        with tarfile.open(args.supplement) as archive:
            archive.extractall(tmp,filter="data")
        report=compare(Path(tmp),args.selected_boundaries)
    if args.write:
        args.write.write_text(json.dumps(report,indent=2)+"\n")
    else:
        assert report == read_json(STUDY/"compatibility.json")
    print(report["episode_orders"], report["fixed_153_cameras"])
