"""Trace each crate across the paired cameras of the filmed game."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from play import HERE

sys.path.insert(0,str(HERE.parent))
from routes import follow
from score import near_point


def compare(root, case, pair):
    traces = {}
    for role,summary in pair.items():
        folder = root/(case+"-"+role)
        with TemporaryDirectory() as tmp:
            study = Path(tmp)
            (study/"score.json").write_text(json.dumps(summary))
            with tarfile.open(study/"game.tar.gz","w:gz",compresslevel=1) as arc:
                for name in ("pictures","pictures.json","turns.jsonl"):
                    arc.add(folder/name,arcname=name)
            win=summary["win"]
            paths,order,turns=follow(study,confirm_win_text={win["after"],win["confirmed"]}.__contains__)
        events=summary["controls_with_following_picture"]["visual_changes"]
        assert len(order)==events.get("single_push",0)+events["final_push"]
        traces[role]=dict(paths=paths,push_order=order,walks=events.get("walk",0),opening=turns[0]["image_sha256"])
    a,b=traces.values()
    assert a["opening"]==b["opening"] and len(a["paths"])==len(b["paths"])
    changes=[]
    for i,(front,back) in enumerate(zip(a["paths"],b["paths"],strict=True),1):
        assert near_point(front[0],back[0])
        if len(front)!=len(back) or not all(near_point(p,q) for p,q in zip(front,back)):
            changes.append(i)
    return dict(case=case,changed_crate_paths=changes,roles=traces)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("scorecard",type=Path)
    p.add_argument("case")
    p.add_argument("output",type=Path)
    a=p.parse_args()
    r=compare(a.root,a.case,json.loads(a.scorecard.read_bytes())["cases"][a.case])
    a.output.write_text(json.dumps(r,indent=2)+"\n")
    print("Crates that took a different path:",r["changed_crate_paths"])
