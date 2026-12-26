"""Verify the other starter games against the selected notebook's same-host circuit."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import tarfile

from race import BENCH,HERE,read


def compare_starters(host,cache,trial_study=HERE):
    previous=BENCH/"numbered-tiles/keyboard-shortcuts/prepared"
    records=run_path(str(BENCH/"maze-reserves/visible-charge/last-point/kaggle/records.py"))
    checks=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/qualification.py"))
    packages=[read(p/"package.json") for p in (previous,trial_study)]
    cache.mkdir(parents=True,exist_ok=True)
    def download(study,name):
        assets=read(study/"archives.json")
        return records["require_asset"](cache,assets["release"],name,assets["files"])
    with TemporaryDirectory() as tmp:
        groups=[]
        for role,source,name,pin in zip(("release","trial"),(previous,trial_study),(host+"-stock.tar.gz",host+"-starters.tar.gz"),packages,strict=True):
            folder=Path(tmp)/role
            with tarfile.open(download(source,name)) as archive:
                archive.extractall(folder,filter="data")
            assert read(folder/"current/practice.json")["source_sha256"]==pin["agent"]
            groups.append(checks["read_circuit"](folder/"current",pin["notebook"]))
        games=checks["compare_circuits"](*groups)
        other=[v for k,v in games.items() if k!="off_line"]
        assert len(other)==3
        saves=(checks["verify_saves"](folder/"saves",packages[1],download(trial_study,"sdcp-contest.ipynb"),packages[1]["native_helpers"])
               if host=="ubuntu" else [])
    return dict(host=host,release=packages[0]["notebook"],trial=packages[1]["notebook"],games=games,save_layouts=saves,
                other_three_match=all(g["qualifies"] for g in other))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("host",choices=("mac","ubuntu"))
    p.add_argument("cache",type=Path)
    a=p.parse_args()
    expected=read(HERE/(a.host+"-starters.json"))
    result=compare_starters(a.host,a.cache)
    if result!=expected:raise ValueError("The starter circuit differs from the published scorecard")
    print(a.host,result["other_three_match"],result["save_layouts"])
