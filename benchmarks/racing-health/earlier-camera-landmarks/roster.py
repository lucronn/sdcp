"""Run the frozen notebook in the four original games and compare the same-host selected circuit."""
import argparse
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from run import BENCH, HERE, ORGANIZER, read, save

SELECTED=BENCH/"numbered-tiles/keyboard-shortcuts/prepared"

def compare(host, earlier, current, book):
    common=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/qualification.py"))
    entrant=read(HERE/"package.json")
    with TemporaryDirectory() as folder:
        a,b=Path(folder)/"previous",Path(folder)/"candidate"
        for path,target in [(earlier,a),(current,b)]:
            with tarfile.open(path) as archive:archive.extractall(target,filter="data")
        left=common["read_circuit"](a/"current",read(SELECTED/"package.json")["notebook"])
        right=common["read_circuit"](b/"current",entrant["notebook"])
        results=common["compare_circuits"](left,right)
        saves=common["verify_saves"](b/"saves",entrant,book,entrant["native_helpers"]) if host=="ubuntu" else []
    return dict(host=host,games=results,save_layouts=saves,passed=all(r["qualifies"] for r in results.values()))

def run(root, local, cache):
    ORGANIZER["stage"](root,local,study=HERE,test_pattern="test_race_history_components.py")
    (root/"evidence").mkdir(exist_ok=True)
    host="mac" if local else "ubuntu"
    stock=BENCH/"unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py"
    candidate=(root/"trial").resolve().parent
    subprocess.run([sys.executable,stock,root/"stock","--kit",root/"kit","--candidate",candidate,
                    "--expected-notebook",read(HERE/"package.json")["notebook"],*([] if local else ["--saves"])],check=True)
    name=host+"-stock.tar.gz"
    output=root/"evidence"/name
    run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"](root/"stock/records",output)
    assets=read(SELECTED/"archives.json")
    require=run_path(str(BENCH/"maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    cache.mkdir(parents=True,exist_ok=True)
    prior=require(cache,assets["release"],name,assets["files"])
    report=compare(host,prior,output,candidate/"sdcp-contest.ipynb")
    save(root/"evidence"/"roster.json",report)
    print(host,report["passed"],report["save_layouts"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=lambda s:Path(s).resolve())
    p.add_argument("--local",nargs=3,type=lambda s:Path(s).resolve())
    p.add_argument("--cache",type=lambda s:Path(s).resolve())
    a=p.parse_args()
    run(a.root,a.local,a.cache or a.root/"baseline-archives")
