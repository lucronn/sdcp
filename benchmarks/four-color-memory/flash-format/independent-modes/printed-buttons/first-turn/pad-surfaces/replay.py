"""Replay frozen notebook callbacks from recorded camera packets on the local CPU."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
callback = run_path(str(HERE.parents[4]/"repeated-views/replay_cpu.py"))["replay"]


def run_one(package, kit, folder, role, count):
    source = package/"installed"
    pins = json.loads((HERE/"builds.json").read_bytes())[role]
    for field, file in (("agent","agent.py"),("flash_sequence","flash_sequence.py")):
        assert sha256((source/file).read_bytes()).hexdigest()==pins[field]
    packets = json.loads((folder/"pictures.json").read_bytes())
    turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    assert [t["frame"] for t in turns] == list(range(4,597,4))
    camera = [(round(t*20),key) for packet in packets for t,key in packet["recent"]]
    assert [t for t,key in camera] == list(range(1,597))
    result = dict(opening=camera[0][1],pictures=len(camera),distinct=len({k for _,k in camera}),
                  recorded_controls=len(turns),recorded_skips=sum(t["tool"]=="skip" for t in turns))
    if count:
        sys.path.insert(0,str(source))
        from flash_sequence import MenuGrowingPattern
        original=MenuGrowingPattern.locate
        measured=[]
        def locate(self,image):
            points=original(self,image)
            measured.append(len(points))
            return points
        with patch.object(MenuGrowingPattern,"locate",locate):
            callback(source,kit,folder)
        result.update(board_scans=len(measured))
    else:
        timed=callback(source,kit,folder)
        result["cpu_ms"]=timed["total_cpu_ns"]/1e6
    return result


def compare(previous, trial, kit, clipped, regression, independent):
    packages={"previous":previous,"trial":trial}
    def one(role, folder, count=False):
        call=[sys.executable,__file__,"--one",packages[role],kit,folder,"--role",role]
        if count:
            call.append("--count")
        return json.loads(subprocess.check_output(call))
    clipped_results={role:one(role,clipped,True) for role in packages}
    timings={role:[] for role in packages}
    for i in range(6):
        for role in list(packages)[::1 if i%2==0 else -1]:
            timings[role].append(one(role,clipped)["cpu_ms"])
    for role,result in clipped_results.items():
        result.update(cpu_ms=timings[role],median_cpu_ms=median(timings[role]))
    matches={}
    for case,folder in [(k,regression/("regression-"+k)) for k in ("show-all","only-new","ambiguous")]+[
            ("first-author",independent/"fresh-trial"),("second-author",independent/"transfer-trial")]:
        matches[case]={role:one(role,folder) for role in packages}
    return dict(clipped=clipped_results,recorded_regressions=matches)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--one",type=Path,nargs=3)
    cli.add_argument("--role",choices=("previous","trial"))
    cli.add_argument("--count",action="store_true")
    for key in ("previous","trial","kit","clipped","regression","independent","output"):
        cli.add_argument("--"+key,type=Path)
    a=cli.parse_args()
    if a.one:
        print(json.dumps(run_one(*a.one,a.role,a.count)))
    else:
        result=compare(a.previous,a.trial,a.kit,a.clipped,a.regression,a.independent)
        a.output.write_text(json.dumps(result,indent=2)+"\n")
        print({k:(v["board_scans"],v["median_cpu_ms"]) for k,v in result["clipped"].items()})
