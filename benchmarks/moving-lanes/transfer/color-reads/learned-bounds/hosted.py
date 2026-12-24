"""Install the frozen public notebook, rebuild its candidate, and restore the three original games."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
HOST = BENCH/"submission-output/public-roster/hosted-linux"
PACK = BENCH/"unfamiliar-paddle/camera-storage/pack.py"


def stage(root, *, road=False):
    pins = json.loads((HERE/"notebooks.json").read_bytes())
    if road:
        pins["candidate"] = json.loads((HERE/"road-margins/notebook.json").read_bytes())["candidate"]
    release = {"release":"hidden-log-evidence","notebook":pins["previous"],
               "source":"5307b5782b000c4ff290fc6649d007c77cade7af82dc7e78306ba2c65adaa8ae"}
    prepare=runpy.run_path(str(HOST/"prepare.py"))
    root.mkdir(parents=True, exist_ok=False)
    installed=root/"installed"
    prepare["stage"](installed,notebook_release=release)
    shutil.copytree(installed/"source",root/"previous")
    shutil.copytree(installed/"source",root/"candidate")
    subprocess.run(["patch","-p1","-i",HERE/"reader.patch"],cwd=root/"candidate",check=True)
    subprocess.run(["patch","-p1","-i",HERE/"columns.patch"],cwd=root/"candidate",check=True)
    shutil.copyfile(HERE/"test_learned_color.py",root/"candidate/tests/test_learned_color.py")
    if road:
        road_study = HERE / "road-margins"
        subprocess.run(["patch","-p1","-i",road_study/"road.patch"],cwd=root/"candidate",check=True)
        shutil.copyfile(road_study/"test_road_margins.py",root/"candidate/tests/test_road_margins.py")
    for role in ("previous","candidate"):
        folder=root/role
        book=root/(role+".ipynb")
        subprocess.run([sys.executable,"build_submission.py",book],cwd=folder,check=True)
        raw=book.read_bytes()
        assert sha256(raw).hexdigest()==pins[role]
        cell = next(c for c in json.loads(raw)["cells"] if c["id"]=="native-helpers")
        code = "".join(cell["source"]) + "\nassert len(results)==6 and all(results.values())\n"
        subprocess.run([sys.executable,"-c",code],cwd=folder,check=True)
    kit=installed/"kit"
    subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],cwd=root/"candidate",
                   env={**os.environ,"PYTHONPATH":str(kit)},check=True)
    cameras=root/"cameras"
    cameras.mkdir()
    for course,digest in json.loads((HERE/"cameras.json").read_bytes()).items():
        name=course+"-trial.camera.tar.zst"
        archive=cameras/name
        data=prepare["fetch"]("https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/"+name)
        assert sha256(data).hexdigest()==digest
        archive.write_bytes(data)
        subprocess.run([sys.executable,PACK,"--unpack",archive,cameras/course],check=True)
    if road:
        margins = {}
        for course in json.loads((HERE/"cameras.json").read_bytes()):
            out = subprocess.check_output([sys.executable,road_study/"audit_margins.py",root/"candidate",
                                           kit,cameras/course/"cameras/trial"])
            margins[course] = json.loads(out)
        (root/"margins.json").write_text(json.dumps(margins,indent=2)+"\n")
    for mode, name in (("audit","boards"),("timing","timing")):
        with (root/(name+".json")).open("w") as output:
            subprocess.run([sys.executable,HERE/"measure.py",root,kit,mode],stdout=output,check=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--road",action="store_true")
    args=parser.parse_args()
    stage(args.root.resolve(), road=args.road)
