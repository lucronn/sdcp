"""Run the remaining registered native circuits through the existing organizer harness."""
import json
from pathlib import Path
from runpy import run_path
import sys


def run(host, project, official, study, book, runner, collector, packer):
    candidate = json.loads((study/"identity.json").read_bytes())["candidate"]
    dest = study/host
    if host == "linux":
        assert json.loads((dest/"records/ordinary.job.json").read_bytes())["exit"] == 0
        harness = project/"runs/maze-bank-stairs-20261220/nearby-flower/exact-reader/built/candidate-project"
        modes = ["profiled"]
    elif host == "mac":
        assert json.loads((study/"july.job.json").read_bytes())["exit"] == 0
        assert json.loads((study/"mac-checks.json").read_bytes())["candidate"] == candidate
        dest.mkdir(exist_ok=False)
        harness = project
        modes = ["ordinary","profiled"]
    else:
        raise ValueError(host)
    for mode in modes:
        run_path(str(runner))["run_job"](harness,official,dest,host,mode,"candidate",{"candidate":book},
                                        profiled=mode=="profiled",expected_notebook=candidate)
        run_path(str(collector))["collect"](dest,dest/"records",packer,[mode])


if __name__ == "__main__":
    run(sys.argv[1],*(Path(v).resolve() for v in sys.argv[2:]))
