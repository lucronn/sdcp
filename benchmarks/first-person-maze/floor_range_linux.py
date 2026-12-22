"""Measure the selected notebook and exact floor reader on a native Ubuntu maze recording."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def run(root, case, study):
    course={"a":"December","b":"February"}[case]
    config=json.loads((study/"practice.json").read_bytes())
    pins=json.loads((study/"builds.json").read_bytes())
    stage=runpy.run_path(str(HERE.parent/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    staged=root/"organizer"
    stage(staged,notebook_release={"release":config["parent"],"source":config["source"],"notebook":config["notebook"]})
    selected=staged/"source"
    build=runpy.run_path(str(HERE.parent/"pictured-minefield/responsive-grid/play.py"))["patched_book"]
    trial,book=build(root,"floor-range",selected,[study/"reader.patch"],pins["trial"]["notebook"])
    for path, notebook in ((selected,staged/"sdcp-contest.ipynb"),(trial,book)):
        cell=next(c for c in json.loads(notebook.read_bytes())["cells"] if c["id"]=="native-helpers")
        subprocess.run([sys.executable,"-"],input="".join(cell["source"]),text=True,cwd=path,check=True)
    score=json.loads((HERE/"returning-width/ubuntu-original-courses.json").read_bytes())["games"][course]
    data=root/"original"
    data.mkdir()
    archive=data/score["public_archive"]
    url="https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/"+archive.name
    subprocess.run(["curl","-fsSL","--retry","3","-o",archive,url],check=True)
    assert archive.stat().st_size==score["bytes"]
    with archive.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==score["sha256"]
    subprocess.run(["tar","--zstd","-xf",archive,"-C",data],check=True)
    folder=root/"depth"
    folder.mkdir()
    report=folder/"timing.json"
    with report.open("wb") as out:
        subprocess.run([sys.executable,HERE/"floor_range_timing.py",selected,trial,staged/"kit",data/"cameras"/case],
                       stdout=out,check=True)
    measured=json.loads(report.read_bytes())
    assert measured["notebooks"]=={"selected":pins["release"]["notebook"],"candidate":pins["trial"]["notebook"]}
    print(course,measured["median_cpu_ms"],measured["median_p95_ms"],measured["passed"],flush=True)
    if not measured["passed"]:
        raise RuntimeError("The native timing missed the registered threshold")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("case",choices=("a","b"))
    parser.add_argument("--study",type=Path,default=HERE/"floor-range")
    args=parser.parse_args()
    run(args.root.resolve(),args.case,args.study.resolve())
