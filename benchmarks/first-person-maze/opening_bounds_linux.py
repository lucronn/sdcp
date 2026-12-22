"""Rebuild both pinned readers and compare their first decisions on one native camera."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

from ubuntu_maze import prepare

HERE=Path(__file__).resolve().parent


def measure(root,case):
    course={"a":"December","b":"February","c":"April"}[case]
    if case=="c":
        archived=json.loads((HERE/"center-doorway/selected-ubuntu-april.json").read_bytes())
        asset=archived["source_archive"]
    else:
        archived=json.loads((HERE/"returning-width/ubuntu-original-courses.json").read_bytes())["games"][course]
        asset=archived["public_archive"]
    roots={}
    pins={}
    for role,name in (("previous","doorway-floor-crop"),("revised","opening-bounds")):
        work=root/role
        source,kit,book=prepare(work,name)
        expected=json.loads((HERE/name/"builds.json").read_bytes())["trial"]["notebook"]
        with book.open("rb") as stream:assert file_digest(stream,"sha256").hexdigest()==expected
        helper=next(cell for cell in json.loads(book.read_bytes())["cells"] if cell["id"]=="native-helpers")
        subprocess.run([sys.executable,"-c","".join(helper["source"])+"\nassert all(results.values())"],cwd=source,check=True)
        roots[role]=source
        pins[role]=expected
    evidence=root/"evidence"
    evidence.mkdir()
    archive=evidence/asset
    url="https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/"+asset
    subprocess.run(["curl","-fsSL","--retry","3","-o",archive,url],check=True)
    assert archive.stat().st_size==archived["bytes"]
    with archive.open("rb") as stream:assert file_digest(stream,"sha256").hexdigest()==archived["sha256"]
    subprocess.run(["tar","-xf",archive,"-C",evidence],check=True)
    game=evidence/"cameras"/case
    command=[sys.executable,HERE/"opening_bounds_timing.py",roots["previous"],roots["revised"],kit,game]
    data=json.loads(subprocess.check_output(command))
    data["notebooks"]=pins
    data["native_camera_archive_sha256"]=archived["sha256"]
    target=root/"depth"
    target.mkdir()
    (target/"timing.json").write_text(json.dumps(data,indent=2)+"\n")
    print(course,data["median_first_cpu_ms"],data["passed"],flush=True)
    if not data["passed"]:
        raise RuntimeError("Opening decision missed the registered CPU reduction")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("case",choices=("a","b","c"))
    a=p.parse_args()
    measure(a.root.resolve(),a.case)
