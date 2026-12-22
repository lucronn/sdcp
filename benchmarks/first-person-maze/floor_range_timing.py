"""Check every depth measurement and time complete decisions on the two finished games."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import platform
from contextlib import ExitStack
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from PIL import __version__ as pillow_version

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"moving-lanes/transfer/color-reads"))
from measure import replay, sample


def audit(earlier, revised, kit, camera):
    sys.path[:0] = [str(revised),str(kit)]
    import agent
    import corridor
    spec = spec_from_file_location("baseline_depth",earlier/"corridor.py")
    reference = module_from_spec(spec)
    spec.loader.exec_module(reference)
    checked = 0
    candidate = corridor.photographed_depth
    def equal(actual,expected):
        nonlocal checked
        np.testing.assert_equal(actual,expected)
        for key in ("view","columns"):
            if key in actual:
                for new,old in zip(actual[key],expected[key],strict=True):
                    np.testing.assert_array_equal(new,old,strict=True)
        checked += 1
    def compare_output(*args,**kwargs):
        actual = candidate(*args,**kwargs)
        equal(actual,reference.photographed_depth(*args,**kwargs))
        return actual
    crops = []
    pending = []
    if hasattr(agent,"game_thumbnail_region"):
        crop_reader,field_reader=agent.game_thumbnail_region,corridor.depth_field
        def checked_crop(jpeg,target,area):
            result=crop_reader(jpeg,target,area)
            if result is not None:
                full=agent.game_thumbnail(jpeg,target[0])
                assert full.size==target and full.crop(area).tobytes()==result.tobytes()
                left,horizon,right,bottom=area
                assert not pending
                pending.append((full,(left,2*horizon-bottom,right,bottom)))
                crops.append((result.width*result.height,full.width*full.height))
            return result
        def checked_field(field,floor,**options):
            result=field_reader(field,floor,**options)
            if pending:
                full,box=pending.pop()
                equal(result,reference.photographed_depth(full,box,floor,**options))
            return result
    with ExitStack() as observers:
        observers.enter_context(patch.object(corridor,"photographed_depth",compare_output))
        if hasattr(agent,"game_thumbnail_region"):
            observers.enter_context(patch.object(agent,"game_thumbnail_region",checked_crop))
            observers.enter_context(patch.object(corridor,"depth_field",checked_field))
        moves = replay(revised,kit,camera)
    assert checked and not pending and moves["matching"] == moves["turns"]
    audit_result={"depth_observations":checked,"decisions":moves}
    if crops:
        audit_result["crops"]={"calls":len(crops),"returned_pixels":sum(a for a,b in crops),
                               "full_thumbnail_pixels":sum(b for a,b in crops)}
    return audit_result


def paired(earlier, revised, kit, camera):
    source = {"selected":earlier,"candidate":revised}
    pins = {}
    for label, folder in source.items():
        with TemporaryDirectory() as temp:
            book=Path(temp)/"player.ipynb"
            subprocess.run([sys.executable,"build_submission.py",book],cwd=folder,check=True)
            pins[label]=sha256(book.read_bytes()).hexdigest()
    assert pins["selected"] == json.loads((camera/"practice.json").read_bytes())["notebook_sha256"]
    checked = json.loads(subprocess.check_output([sys.executable,__file__,earlier,revised,kit,camera,"--audit"]))
    runs = {role:[] for role in source}
    for pair in range(5):
        order = ("selected","candidate") if pair%2==0 else ("candidate","selected")
        for role in order:
            args = [sys.executable,__file__,earlier,source[role],kit,camera,"--sample"]
            row = json.loads(subprocess.check_output(args))
            assert row["controls"] == checked["decisions"]
            runs[role].append(row)
    assert len({r["camera_sha256"] for samples in runs.values() for r in samples})==1
    cpu = {role:median(row["cpu_ms"] for row in rows) for role,rows in runs.items()}
    p95 = {role:median(row["p95_ms"] for row in rows) for role,rows in runs.items()}
    reduction = 1-cpu["candidate"]/cpu["selected"]
    return {"notebooks":pins,"camera":camera.name,"platform":platform.platform(),
            "python":platform.python_version(),"numpy":np.__version__,"pillow":pillow_version,
            "clock":"thread_time_ns inside Agent.step","audit":checked,"samples":runs,
            "median_cpu_ms":cpu,"median_p95_ms":p95,"cpu_reduction_fraction":reduction,
            "passed":reduction>=.10 and p95["candidate"]<=1.05*p95["selected"]}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("earlier","revised","kit","camera"):
        cli.add_argument(name,type=lambda x:Path(x).resolve())
    group=cli.add_mutually_exclusive_group()
    group.add_argument("--audit",action="store_true")
    group.add_argument("--sample",action="store_true")
    a=cli.parse_args()
    if a.audit:
        result=audit(a.earlier,a.revised,a.kit,a.camera)
    elif a.sample:
        result=sample(a.revised,a.kit,a.camera)
    else:
        result=paired(a.earlier,a.revised,a.kit,a.camera)
    print(json.dumps(result,indent=2))
