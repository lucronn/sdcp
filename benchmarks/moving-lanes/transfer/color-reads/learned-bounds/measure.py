"""Time ordinary notebook decisions and reconcile every mask, board, and original action."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

import numpy as np
from PIL import __version__ as PILLOW

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "multiple-frogs")]
from boards import reader, check
from replay import replay

COURSES = ("january","february","march")


def camera(root, course):
    return root / "cameras" / course / "cameras/trial"


def sample(root, kit, role, course):
    times = []
    record = replay(root/role,kit,camera(root,course),decision_times=times)
    assert len(times) == record["matching"] == record["turns"] == 449, record
    return {"decisions":record["turns"],"matching":record["matching"],"total_ms":sum(times)/1e6,
            "p95_ms":float(np.percentile(times,95))/1e6,
            "pictures_sha256":sha256((camera(root,course)/"pictures.json").read_bytes()).hexdigest()}


def audit(root):
    sys.path.insert(0,str(root/"candidate"))
    old = reader(root/"previous","old_lanes")
    new = reader(root/"candidate","candidate_lanes")
    assert new.rgb_box_reader() is not None
    counts = {}
    original = new.LearnedColor.mask
    def checked(self, pixels):
        result = original(self,pixels)
        distances = old.color_distance(pixels,self.reference)
        control = distances > 44 if self.outside else distances < 44
        assert np.array_equal(control,result)
        counts["masks"] += 1
        counts["pixels"] += result.size
        return result
    new.LearnedColor.mask = checked
    calculate = new.colored_columns
    assert new.rgb_column_reader() is not None
    def check_columns(band, foreground, background):
        result = calculate(band, foreground, background)
        first = old.color_distance(band,foreground.reference) < 44
        second = old.color_distance(band[::2],background.reference) > 44
        assert np.array_equal(result[0],first.sum(axis=0)) and np.array_equal(result[1],second.sum(axis=0))
        counts["column_pairs"] += band.shape[1]
        counts["column_pixel_tests"] += first.size + second.size
        return result
    new.colored_columns = check_columns
    records = {}
    for course in COURSES:
        counts.update(masks=0,pixels=0,column_pairs=0,column_pixel_tests=0)
        data = check([old,new],camera(root,course))
        assert data["pictures"]==898 and data["different"]==0, data
        records[course] = {**data, **counts}
    return records


def paired(root,kit):
    runs = {c:[] for c in COURSES}
    for pair in range(4):
        order = ("previous","candidate") if pair%2==0 else ("candidate","previous")
        for course in COURSES:
            readings = {}
            for role in order:
                cmd = [sys.executable,__file__,root,kit,"sample","--role",role,"--course",course]
                readings[role] = json.loads(subprocess.check_output(cmd))
            runs[course].append({"order":list(order),"readings":readings})
            print(f"Pair {pair+1}: {course}",file=sys.stderr,flush=True)
    result = {}
    for c, records in runs.items():
        summary = {role:{key:median(row["readings"][role][key] for row in records) for key in ("total_ms","p95_ms")}
                   for role in ("previous","candidate")}
        a,b = summary["previous"],summary["candidate"]
        summary["reduction_pct"] = round(100*(1-b["total_ms"]/a["total_ms"]),2)
        summary["qualified"] = b["total_ms"]<=.85*a["total_ms"] and b["p95_ms"]<=1.05*a["p95_ms"]
        result[c] = {**summary,"samples":records}
    return {"platform":platform.platform(),"python":platform.python_version(),"numpy":np.__version__,
            "pillow":PILLOW,"notebooks":{role:sha256((root/(role+".ipynb")).read_bytes()).hexdigest()
                                       for role in ("previous","candidate")},"courses":result}


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("kit",type=Path)
    parser.add_argument("mode",choices=("timing","audit","sample"))
    parser.add_argument("--role",choices=("previous","candidate"))
    parser.add_argument("--course",choices=COURSES)
    args=parser.parse_args()
    root,kit = args.root.resolve(),args.kit.resolve()
    if args.mode=="timing":
        result=paired(root,kit)
    elif args.mode=="audit":
        result=audit(root)
    else:
        result=sample(root,kit,args.role,args.course)
    print(json.dumps(result,indent=2))
