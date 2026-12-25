"""Compare both official circuits and the privately saved notebook with their source receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import gzip
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

import polars as pl
from match import HERE,PADDLE,PINS


def read(p):
    return json.loads(p.read_bytes())


def unpack(archive, target):
    with tarfile.open(archive) as f:
        f.extractall(target,filter="data")


def stock(host,previous,latest,book,kit):
    parent=read(HERE.parent/"archives.json")["qualification-"+host+".tar.gz"]
    assert parent["bytes"]==previous.stat().st_size and parent["sha256"]==sha256(previous.read_bytes()).hexdigest()
    pins=read(HERE/"steady/pins.json")
    assert sha256(book.read_bytes()).hexdigest()==pins["trial"]
    base=PADDLE.parent/"submission-output/public-roster/hosted-linux"
    files=read(base/"inputs.json")["files"]
    for name,digest in files.items():
        assert sha256((kit/name).read_bytes()).hexdigest()==digest,name
    grader=run_path(str(base/"qualification.py"))
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        unpack(previous,tmp/"parent")
        unpack(latest,tmp/"trial")
        parent_game=grader["read_circuit"](tmp/"parent/stock/current",pins["selected"])
        trial_game=grader["read_circuit"](tmp/"trial/current",pins["trial"])
        games=grader["compare_circuits"](parent_game,trial_game)
        saves=[]
        if host=="ubuntu":
            saves=grader["verify_saves"](tmp/"trial/saves",dict(notebook=pins["trial"]),book,
                                         read(HERE/"steady/package.json")["native_helpers"])
    return dict(host=host,kit_files=len(files),games=games,save_layouts=saves,
                passed=all(g["qualifies"] for g in games.values()))


def saved(archive,cameras):
    pin=read(HERE/"steady/pins.json")["trial"]
    with tarfile.open(archive) as hosted,tarfile.open(cameras) as mac:
        info=json.load(hosted.extractfile("hosted.json"))
        assert info["release_notebook"]==pin and info["status"]=="COMPLETE" and info["is_private"]
        assert not any(info[k] for k in ("enable_gpu","enable_tpu","enable_internet"))
        assert info["competition_sources"]==["generalist-gaming-agent"]
        assert pl.read_parquet(hosted.extractfile("submission.parquet")).to_dicts()==[{"game_id":"placeholder","score":0.0}]
        replay={}
        for case in ("exchanged","handoff","late"):
            stem=case+"-trial/"
            original=json.load(mac.extractfile(stem+"practice.json"))
            summary=json.load(hosted.extractfile(case+"/comparison.json"))
            assert original["notebook_sha256"]==pin and summary["notebook"]==info["returned_sha256"]
            assert summary["status"]=="matched" and summary["matching_controls"]==summary["verified_requests"]==original["steps"]==299
            moves=mac.extractfile(stem+"turns.jsonl").read().splitlines()
            wires=mac.extractfile(stem+"camera-requests.jsonl").read().splitlines()
            replies=gzip.decompress(hosted.extractfile(case+"/comparisons.jsonl.gz").read()).splitlines()
            assert len(moves)==len(wires)==len(replies)==299
            for a,b,c in zip(moves,wires,replies,strict=True):
                m,w,r=map(json.loads,(a,b,c))
                assert m["frame"]==w["frame"]==r["frame"] and m["image_sha256"]==r["image"]
                assert r["matches"] and w["wire_sha256"]==r["request"] and r["recorded"]==r["replay"]==[m["tool"],m["params"]]
            replay[case]=summary["matching_controls"]
    return dict(save=info,replayed_controls=replay)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    m=p.add_subparsers(dest="mode",required=True)
    s=m.add_parser("stock")
    s.add_argument("host",choices=("mac","ubuntu"))
    for arg in ("previous","candidate","book","kit","output"):
        s.add_argument(arg,type=Path)
    k=m.add_parser("save")
    for arg in ("archive","cameras","output"):
        k.add_argument(arg,type=Path)
    a=p.parse_args()
    result=stock(a.host,a.previous,a.candidate,a.book,a.kit) if a.mode=="stock" else saved(a.archive,a.cameras)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
