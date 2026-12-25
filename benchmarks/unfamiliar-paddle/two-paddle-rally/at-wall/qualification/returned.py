"""Check the returned Kaggle notebook's photographed inputs and actual actions."""
from argparse import ArgumentParser
from hashlib import sha256
import gzip
import json
from pathlib import Path
import shutil
import tarfile
from tempfile import TemporaryDirectory
import polars as pl

from courts import HERE, PINS, CASES


def pack(root, output):
    with TemporaryDirectory() as directory:
        temp=Path(directory)
        for name in ("hosted.json","submission.parquet"):
            shutil.copy2(root/"verified"/name,temp/name)
        for case in CASES:
            (temp/case).mkdir()
            shutil.copy2(root/case/"comparison.json",temp/case/"comparison.json")
            (temp/case/"comparisons.jsonl.gz").write_bytes(gzip.compress(
                (root/case/"comparisons.jsonl").read_bytes(),mtime=0))
        with tarfile.open(output,"w:gz") as files:
            for item in sorted(temp.rglob("*")):
                if item.is_file():
                    files.add(item,arcname=item.relative_to(temp),recursive=False)


def check(archive, mac_archive):
    with tarfile.open(archive) as saved, tarfile.open(mac_archive) as original:
        hosted=json.load(saved.extractfile("hosted.json"))
        assert hosted["is_private"] and not any(hosted[k] for k in ("enable_gpu","enable_tpu","enable_internet"))
        assert hosted["status"]=="COMPLETE" and hosted["competition_sources"]==["generalist-gaming-agent"]
        assert hosted["release_notebook"]==PINS["trial"]["notebook"] and hosted["source_cells"]==26
        assert hosted["compiled_helpers_in_output"]==json.loads((HERE.parent/"package.json").read_bytes())["native_helpers"]
        parquet=saved.extractfile("submission.parquet").read()
        assert sha256(parquet).hexdigest()==hosted["output"]["sha256"]
        assert pl.read_parquet(parquet).to_dicts()==hosted["output"]["rows"]==[{"game_id":"placeholder","score":0.0}]
        runs={}
        for case in CASES:
            prior="games/"+case+"-trial/"
            practice=json.load(original.extractfile(prior+"practice.json"))
            assert practice["notebook_sha256"]==PINS["trial"]["notebook"]
            result=json.load(saved.extractfile(case+"/comparison.json"))
            assert result["notebook"]==hosted["returned_sha256"] and result["status"]=="matched"
            assert result["verified_requests"]==result["matching_controls"]==practice["steps"]==299
            originals=original.extractfile(prior+"turns.jsonl").read().splitlines()
            wires=original.extractfile(prior+"camera-requests.jsonl").read().splitlines()
            replies=gzip.decompress(saved.extractfile(case+"/comparisons.jsonl.gz").read()).splitlines()
            assert len(originals)==len(wires)==len(replies)==299
            for a,b,c in zip(originals,wires,replies,strict=True):
                move,wire,replay=(json.loads(x) for x in (a,b,c))
                assert move["frame"]==wire["frame"]==replay["frame"]
                assert replay["request"]==wire["wire_sha256"] and replay["image"]==move["image_sha256"]
                assert replay["matches"] and replay["replay"]==replay["recorded"]==[move["tool"],move["params"]]
            runs[case]=result
    return dict(save=hosted,replays=runs)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest="mode",required=True)
    make=subs.add_parser("pack")
    make.add_argument("root",type=Path)
    make.add_argument("output",type=Path)
    verify=subs.add_parser("check")
    verify.add_argument("archive",type=Path)
    verify.add_argument("mac_archive",type=Path)
    verify.add_argument("output",type=Path)
    a=parser.parse_args()
    if a.mode=="pack":
        pack(a.root,a.output)
    else:
        a.output.write_text(json.dumps(check(a.archive,a.mac_archive),indent=2)+"\n")
