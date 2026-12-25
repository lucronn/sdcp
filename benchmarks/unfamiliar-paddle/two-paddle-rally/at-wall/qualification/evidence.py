"""Retain the real camera and circuit ledgers; verify them against the previous release."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import sys
import tarfile
from tempfile import TemporaryDirectory

from courts import HERE, RALLY, PADDLE, PINS, CASES, audit

BENCH=HERE.parents[3]
PREVIOUS=PADDLE/"changed-outlines/rail-scanlines"


def read(path):
    return json.loads(path.read_bytes())


def pack(root, host, dest):
    cases=CASES if host=="mac" else ("mirrored-inverted",)
    archive=run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"]
    with TemporaryDirectory(dir=root) as tmp:
        staged=Path(tmp)
        shutil.copytree(root/"stock/records",staged/"stock")
        games=staged/"games"
        games.mkdir()
        shutil.copy2(root/"games/fixtures.json",games/"fixtures.json")
        for case in cases:
            for role in PINS:
                name=case+"-"+role
                shutil.copytree(root/"games"/name,games/name)
        return archive(staged,dest)


def check(archive, previous, kit, book, host, original_court):
    from opening import verify as verify_opening
    sys.path.insert(0,str(kit))
    sys.path.insert(0,str(PADDLE))
    from kaggle_evaluation.core.relay import Client
    from camera_replay import camera_turns
    serialize=Client("localhost").serialize_request
    cases=CASES if host=="mac" else ("mirrored-inverted",)
    identity=read(PREVIOUS/"archives.json")[host+"-stock.tar.gz"]
    assert sha256(previous.read_bytes()).hexdigest()==identity["sha256"]
    assert len(previous.read_bytes())==identity["bytes"]
    assert sha256(book.read_bytes()).hexdigest()==PINS["trial"]["notebook"]
    with TemporaryDirectory() as temp:
        root=Path(temp)
        for name,path in (("previous",previous),("candidate",archive)):
            with tarfile.open(path) as packed:
                packed.extractall(root/name,filter="data")
        grading=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/qualification.py"))
        previous_game=grading["read_circuit"](root/"previous/current",PINS["selected"]["notebook"])
        current_game=grading["read_circuit"](root/"candidate/stock/current",PINS["trial"]["notebook"])
        games=grading["compare_circuits"](previous_game,current_game)
        records=root/"candidate/games"
        results=audit(records,cases)
        wires={}
        for case in cases:
            for role in PINS:
                name=case+"-"+role
                replies=results[case][role]["replies"]
                wires[name]=sum(1 for _ in camera_turns(records/name,replies,serialize))
                assert wires[name]==replies
        openings={case:verify_opening(original_court,records/(case+"-trial"),case,host) for case in cases}
        summary=dict(cases=results,wire_requests=wires,stock=games,fixtures=read(records/"fixtures.json"),openings=openings)
        if host=="ubuntu":
            summary["saves"]=grading["verify_saves"](root/"candidate/stock/saves",PINS["trial"],book,
                                                    read(HERE.parent/"package.json")["native_helpers"])
        summary["passed"]=all(c["passed"] for c in results.values()) and all(g["qualifies"] for g in games.values())
        return summary


if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="mode",required=True)
    archive=sub.add_parser("pack")
    archive.add_argument("root",type=Path)
    archive.add_argument("host",choices=("mac","ubuntu"))
    archive.add_argument("output",type=Path)
    audit_cli=sub.add_parser("check")
    for name in ("archive","baseline","kit","book"):audit_cli.add_argument(name,type=Path)
    audit_cli.add_argument("host",choices=("mac","ubuntu"))
    audit_cli.add_argument("original_court",type=Path)
    audit_cli.add_argument("output",type=Path)
    a=cli.parse_args()
    if a.mode=="pack":print(pack(a.root,a.host,a.output))
    else:a.output.write_text(json.dumps(check(a.archive,a.baseline,a.kit,a.book,a.host,a.original_court),indent=2)+"\n")
