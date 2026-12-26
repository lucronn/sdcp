"""Check released files against their hashes and reconstruct each host's results from the game archives."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from measure import measure
from play import HERE, SEEDS, read

def verify(assets):
    for filename,pin in read(HERE/"archives.json").items():
        data=(assets/filename).read_bytes()
        assert len(data)==pin["bytes"] and sha256(data).hexdigest()==pin["sha256"],filename
    release=read(HERE/"release.json")
    package=read(HERE/"package.json")
    assert package["installed_tests"]==897 and (HERE/"installed-tests.txt").read_text().rstrip().endswith("OK")
    for filename,key in (("sdcp-contest.ipynb","notebook"),("practice-source.tar.gz","source")):
        assert sha256((assets/filename).read_bytes()).hexdigest()==release[key]==package[key]
    for host,seeds in (("mac",list(SEEDS)),("ubuntu",["tall","fresh-tall"])):
        with TemporaryDirectory() as td,tarfile.open(assets/(host+"-games.tar")) as tar:
            tar.extractall(td,filter="data")
            result=measure(Path(td),seeds)
        assert json.loads(json.dumps(result))==read(HERE/(host+".json"))
        print(host,{s:r["passed"] for s,r in result.items()},flush=True)
    saved=read(HERE/"stock.json")
    with tarfile.open(assets/"stock-replays.tar.gz") as tar:
        assert json.load(tar.extractfile("result.json"))==saved
        for name,row in saved["games"].items():
            with gzip.open(tar.extractfile(name+".jsonl.gz"),"rt") as log:
                turns=[json.loads(line) for line in log]
            assert len(turns)==row["turns"]==149
            assert sum(recorded==actual for _,_,recorded,actual in turns)==row["matches_live"]==149
    film=read(HERE/"film.json")
    assert sha256((assets/"turning-keys.mp4").read_bytes()).hexdigest()==film["sha256"]

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("assets",type=Path)
    verify(p.parse_args().assets)
