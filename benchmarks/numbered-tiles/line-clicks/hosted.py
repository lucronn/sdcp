"""Rebuild both frozen notebooks and repeat the registered live games on Linux."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

from measure import measure
from play import HERE,FIXTURE,CASES,play

BENCH = HERE.parents[1]
FILES = ("pictures","pictures.json","turns.jsonl","camera-requests.jsonl","practice.json",
         "gga_run_details.json","submission.parquet","notebook/listening.json")


def archive_live(live,output):
    with tarfile.open(output,"w:gz",compresslevel=3) as archive:
        for folder in sorted(live.iterdir()):
            for name in FILES:
                source=folder/"game"/name
                if source.exists():
                    archive.add(source,arcname=f"{folder.name}/game/{name}")
            if (folder/"practice.log").exists():
                archive.add(folder/"practice.log",arcname=folder.name+"/practice.log")


def run(root):
    root.mkdir()
    evidence=root/"evidence"
    evidence.mkdir()
    host=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    previous,trial=root/"previous",root/"trial"
    identity=json.loads((HERE/"release.json").read_bytes())
    host["stage"](previous,notebook_release=identity)
    sdk=previous/"kit"
    helpers=run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"]
    trial.mkdir()
    shutil.copytree(previous/"source",trial/"source")
    source=trial/"source"
    subprocess.run(["patch","-p1","-i",HERE/"planner.patch"],cwd=source,check=True)
    shutil.copyfile(HERE/"test_line_clicks.py",source/"tests/test_line_clicks.py")
    subprocess.run([sys.executable,"build_submission.py",trial/"sdcp-contest.ipynb"],cwd=source,check=True)
    pin=json.loads((HERE/"builds.json").read_bytes())["trial"]
    assert sha256((trial/"sdcp-contest.ipynb").read_bytes()).hexdigest()==pin["notebook"]
    assert sha256((source/"agent.py").read_bytes()).hexdigest()==pin["agent"]
    for package in (previous,trial):
        helpers(package)
        (package/"installed").symlink_to(package/"source",target_is_directory=True)
    import os
    with (evidence/"installed-tests.txt").open("x") as log:
        subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],cwd=source,
                       env={**os.environ,"PYTHONPATH":str(sdk)},stdout=log,stderr=subprocess.STDOUT,check=True)
    suite=(evidence/"installed-tests.txt").read_text()
    assert "Ran 917 tests " in suite and suite.rstrip().endswith("OK") and "skipped" not in suite
    assets="fifteen-upstream.tar.gz"
    manifest=json.loads((HERE.parent/"arrow-direction/archives.json").read_bytes())
    data=host["verified"](host["fetch"]("https://github.com/lucronn/sdcp/releases/download/"+identity["release"]+"/"+assets),
                          manifest[assets]["sha256"],assets)
    upstream=root/"upstream"
    with tarfile.open(fileobj=BytesIO(data)) as archive:
        archive.extractall(upstream,filter="data")
    live=root/"live"
    live.mkdir()
    try:
        for side in (3,4):
            FIXTURE["play"](live,upstream,sdk,previous,"reference",side,"click",True)
        for i,case in enumerate(CASES):
            roles=(("previous",previous),("trial",trial))
            for role,package in (roles if i%2==0 else reversed(roles)):
                play(live,upstream,sdk,package,role,case)
        result=measure(live,live,sdk,previous/"installed",evidence/"analysis")
        assert result["clean"] and result["fresh_pass"] and result["clock_win"],result
    finally:
        archive_live(live,evidence/"ubuntu-cameras.tar.gz")

if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
