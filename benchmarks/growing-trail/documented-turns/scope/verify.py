"""Validate the correction’s released bytes, full request ledgers, and two live negative-control games."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from audit import HERE, live, read

def verify(assets, original_assets):
    for filename,pin in read(HERE/"archives.json").items():
        path=assets/filename
        assert path.stat().st_size==pin["bytes"] and sha256(path.read_bytes()).hexdigest()==pin["sha256"]
    pin=read(HERE/"release.json")
    for name,field in (("sdcp-contest.ipynb","notebook"),("practice-source.tar.gz","source")):
        assert sha256((assets/name).read_bytes()).hexdigest()==pin[field]
    parent=read(original_assets/"sdcp-contest.ipynb")
    child=read(assets/"sdcp-contest.ipynb")
    a,b=parent.pop("cells"),child.pop("cells")
    assert parent==child and [x["id"] for x in a]==[x["id"] for x in b]
    assert [x["id"] for x,y in zip(a,b,strict=True) if x!=y]==["growing-trail"]
    assert read(HERE/"package.json")["installed_tests"]==898 and (HERE/"installed-tests.txt").read_text().rstrip().endswith("OK")
    initial,corrected=(read(HERE/n) for n in ("initial.json","corrected.json"))
    assert initial["source_requests"]==corrected["source_requests"] and initial["picture"]==corrected["picture"]
    assert [r["controls"] for r in initial["rows"]]==[r["controls"] for r in corrected["rows"]]
    assert len(corrected["rows"])==58 and all(r["correct"] for r in corrected["rows"])
    assert {r["style"] for r in initial["rows"] if not r["correct"]}=={"negated-wasd","menu-wasd","camera-arrows"}
    with tarfile.open(assets/"stock-replays.tar.gz") as tar:
        stock=json.load(tar.extractfile("result.json"))
        assert stock==read(HERE/"stock.json") and stock["passed"]
        for name in stock["games"]:
            with gzip.open(tar.extractfile(name+".jsonl.gz"),"rt") as f:
                turns=[json.loads(line) for line in f]
            assert len(turns)==sum(recorded==actual for _,_,recorded,actual in turns)==149
    with tarfile.open(assets/"replayed-turns.tar.gz") as tar:
        result=json.load(tar.extractfile("replays.json"))
        assert result==read(HERE/"replays.json") and len(result)==15
        for name,counts in result.items():
            with gzip.open(tar.extractfile(name+".jsonl.gz"),"rt") as f:
                turns=[json.loads(line) for line in f]
            assert [r[0] for r in turns]==list(range(4,600,4))
            assert sum(original==actual for _,_,original,actual in turns)==counts["matches_live"]==149
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        with tarfile.open(assets/"control-games.tar") as tar:
            tar.extractall(folder/"new",filter="data")
        base=original_assets/"mac-games.tar"
        assert sha256(base.read_bytes()).hexdigest()==read(HERE.parent/"archives.json")[base.name]["sha256"]
        with tarfile.open(base) as tar:
            tar.extract("fresh-tall-sentences-candidate.tar.gz",folder/"original",filter="data")
        live(folder/"new",folder/"original",folder/"result.json")
        assert read(folder/"result.json")==read(HERE/"live.json")
    print("Corrected notebook, all 58 instructions, picture and control ledgers, and live sessions verified.")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("assets",type=Path)
    p.add_argument("original_assets",type=Path)
    a=p.parse_args()
    verify(a.assets,a.original_assets)
