"""A same-thread diagnostic for two builds that differ only in the JPEG reader."""
from hashlib import sha256
from importlib import util
import json
from pathlib import Path
from statistics import median
import sys
from unittest.mock import patch

from measure import read, run, sequence


def load_reader(directory, name):
    spec = util.spec_from_file_location(name, directory/"jpeg_rows.py")
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module._decoder() is None:
        raise RuntimeError("Missing packaged native JPEG reader")
    return module


def diagnose(selected, trial, kit, camera):
    python_sources = {p.name:p.read_bytes() for p in selected.glob("*.py")}
    if python_sources != {p.name:p.read_bytes() for p in trial.glob("*.py")}:
        raise ValueError("Whole-player Python sources must match")
    libraries = {}
    for name, directory in (("selected",selected),("trial",trial)):
        pins = read(directory.parent/"package.json")
        assert sha256((directory.parent/"sdcp-contest.ipynb").read_bytes()).hexdigest()==pins["notebook"]
        libraries[name] = load_reader(directory, name+"_jpeg_rows")
    sys.path[:0] = [str(selected),str(kit)]
    from agent import Agent
    records = sequence(camera)
    target = None

    def timed(name):
        nonlocal target
        with patch.dict(sys.modules, {"jpeg_rows":libraries[name]}):
            measured = run(Agent(), records)
        if target is None:
            target = measured["actions"]
        if measured["actions"] != target or measured["matching_original"] != len(records):
            raise ValueError("Changed control in same-thread diagnostic")
        return measured["total_ms"]

    for name in libraries:
        timed(name)
    blocks = []
    savings = []
    spreads = {name:[] for name in libraries}
    for index in range(8):
        order = ["selected","trial","trial","selected"]
        if index%2:
            order = ["trial","selected","selected","trial"]
        values = [timed(name) for name in order]
        blocks.append({"order":order, "cpu_ms":values})
        times = {name:[v for label,v in zip(order,values,strict=True) if label==name] for name in libraries}
        savings.append(100*(1-median(times["trial"])/median(times["selected"])))
        for name,(first,second) in times.items():
            spreads[name].append(100*abs(second-first)/first)
    return {"decisions":len(records),"actions_sha256":target,"identical_python_sources":len(python_sources),
            "blocks":blocks,"median_within_block_saved_percent":median(savings),"faster_blocks":sum(s>0 for s in savings),
            "median_absolute_same_reader_difference_percent":{name:median(values) for name,values in spreads.items()}}


if __name__ == "__main__":
    print(json.dumps(diagnose(*(Path(x).resolve() for x in sys.argv[1:])),indent=2))
