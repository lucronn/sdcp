"""Confirm a covered target and a win through the ordinary practice command."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

import polars as pl

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
CRATES = STUDY.parent
BENCH = CRATES.parent


def read(path):
    return json.loads(path.read_bytes())


def turns(folder):
    return [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]


def check(root, book, release=STUDY/"release.json"):
    pins = read(release)
    photo = run_path(str(CRATES/"score.py"))
    camera, normal = root/"camera", root/"normal"
    result = photo["audit"](camera, seconds=12, include_history=True)
    assert result["win"] and result["notebook"] == pins["notebook"] == sha256(book.read_bytes()).hexdigest()
    a,b = turns(camera),turns(normal)
    fields = ("frame","image_sha256","tool","params")
    assert len(a) == len(b) == 59
    assert all(all(i[k]==j[k] for k in fields) for i,j in zip(a,b,strict=True))
    for folder, rows in ((camera,a),(normal,b)):
        logs = read(folder/"practice.json")
        official, = read(folder/"gga_run_details.json")["per_game_results"]
        row, = pl.read_parquet(folder/"submission.parquet").to_dicts()
        assert logs["gateway_row"] == row and logs["game_s"] == 12 and logs["steps"] == len(rows)
        assert logs["seed"]==result["seed"] and logs["notebook_sha256"]==pins["notebook"]
        assert official["status"]=="ok" and not any(logs[k] for k in ("agent_errors","refused","dropped"))
    def picture(row):
        digest=row["image_sha256"]
        return photo["photograph"](camera/"pictures"/(digest+".jpg"),digest)
    before,after=map(picture,a[:2])
    near=photo["near_point"]
    old,new=before["gold"]+before["green"],after["gold"]+after["green"]
    assert len(old)==len(new)==4 and all(any(near(p,q) for p in new) for q in old)
    assert len(before["goals"]+before["green"])==3 and len(after["goals"]+after["green"])==4
    assert not near(before["player"],after["player"]) and any(near(before["player"],p) for p in after["goals"])
    assert a[0]["tool"]=="press_key" and a[1]["previous"]["ok"]
    win_frame = result["win"]["frame"]
    displayed = [row["frame"] for row in b if row["frame"] >= win_frame and row["image_sha256"] == result["win"]["after"]]
    assert len(displayed)>=2 and displayed[1]-displayed[0]==4
    return dict(notebook=pins["notebook"],opening=a[0]["image_sha256"],seed=result["seed"],visible_targets_before=3,
                visible_targets_after=4,first_key=a[0]["key"],next_picture=a[1]["image_sha256"],raw_camera=result,
                normal_entry=dict(matching_controls_and_pictures=len(b),first_confirmed_win=displayed[0],second=displayed[1]))


def run(root, package, book, *, release=STUDY/"release.json", sdk=None):
    root.mkdir(parents=True)
    fixture=run_path(str(CRATES/"covered-target/fixture.py"))["stage"]
    kit=root/"kit"
    fixture(sdk or package/"kit",kit,13,[1050,880])
    modules=package/"installed"
    for name, command in [("camera",[sys.executable,BENCH/"unfamiliar-paddle/play.py",modules,kit,book,root/"camera","warehouse",
                                    "--minutes",".2","--day","2028-07-20","--seed-salt","covered-square-13"]),
                          ("normal",[sys.executable,modules/"practice_notebook.py",book,root/"normal","--official",kit,"--games","warehouse",
                                    "--minutes",".2","--practice-date","2028-07-20","--practice-seed-salt","covered-square-13",
                                    "--reuse-tool-catalog","--hash-frames"])]:
        with (root/(name+".log")).open("w") as log:
            subprocess.run(command,cwd=modules,stdout=log,stderr=subprocess.STDOUT,check=True)
    output=check(root,book,release)
    (root/"result.json").write_text(json.dumps(output,indent=2)+"\n")
    with tarfile.open(root/"hidden-target.tar.gz","w:gz",compresslevel=3) as archive:
        for folder in ("camera","normal"):
            files=["turns.jsonl","practice.json","submission.parquet","gga_run_details.json"]
            if folder=="camera":
                files.extend(("pictures","pictures.json","camera-requests.jsonl"))
            for file in files:
                archive.add(root/folder/file,arcname=folder+"/"+file)
        archive.add(kit/"practice-fixture.json",arcname="fixture.json")
    print(output["raw_camera"]["win"],output["normal_entry"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("package",type=Path)
    cli.add_argument("notebook",type=Path)
    cli.add_argument("--release",type=Path,default=STUDY/"release.json")
    cli.add_argument("--sdk",type=Path)
    args=cli.parse_args()
    run(args.root.resolve(),args.package.resolve(),args.notebook.resolve(),
        release=args.release.resolve(),sdk=args.sdk.resolve() if args.sdk else None)
