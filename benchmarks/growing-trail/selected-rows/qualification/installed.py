"""Install the public selection and play the last remapped game through the normal practice command."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from io import BytesIO
import json
import subprocess
import sys
import tarfile
import pyarrow.parquet as pq

from circuit import BENCH, DATE, HERE, SALT, read, write
sys.path.insert(0, str(BENCH / "submission-output"))
from sync_notebook import selected_release, sync

def pack(output):
    with tarfile.open(output/"installed-entry.tar.gz","w:gz",compresslevel=6) as archive:
        for name in ("practice.json","turns.jsonl","gga_run_details.json","submission.parquet","notebook/listening.json"):
            archive.add(output/"game"/name,arcname=name)

def verify_install(archive,original,receipt):
    pin=read(HERE/"release.json")
    assert all(receipt[k]==v for k,v in pin.items())
    for install in receipt["installs"].values():
        assert install["notebook"]==pin["notebook"] and install["link"]==f'by-sha256/{pin["notebook"]}.ipynb'
    assert set(receipt["installs"])=={"fresh","project"}
    def controls(payload):
        return [(r["frame"],r["image_sha256"],r["tool"],r["params"]) for r in map(json.loads,payload.splitlines())]
    with tarfile.open(original) as live,tarfile.open(archive) as installed:
        game=receipt["game"]
        before=controls(live.extractfile(f"candidate/games/{game}/turns.jsonl").read())
        after=controls(installed.extractfile("turns.jsonl").read())
        run=json.load(installed.extractfile("practice.json"))
        native,=json.load(installed.extractfile("gga_run_details.json"))["per_game_results"]
        listener=json.load(installed.extractfile("notebook/listening.json"))
        saved=pq.read_table(BytesIO(installed.extractfile("submission.parquet").read())).to_pylist()
        assert saved==[run["gateway_row"]] and native["game_id"]==run["game"]==game
        assert run["notebook_sha256"]==listener["notebook_sha256"]==pin["notebook"]
        assert native["status"]=="ok" and not native["action_errors"] and not native["dropped"]
        assert run["seed"]==native["seed"]==receipt["seed"] and not run["agent_errors"]
        assert before==after and len(after)==run["steps"]==receipt["identical_decisions_and_pictures"]==149

def run(project,kit,camera,output):
    output.mkdir(parents=True)
    tag = read(HERE/"release.json")
    observed = selected_release(include_source=True)
    assert all(observed[k]==v for k,v in tag.items())
    installs = {}
    for name,path in (("fresh",output/"fresh"),("project",project)):
        path.mkdir(parents=True, exist_ok=True)
        install = sync(path)
        checked = sync(path,check=True)
        entry = path/checked["entry"]
        assert checked["notebook"]==tag["notebook"]==sha256(entry.read_bytes()).hexdigest() and not checked["changed"]
        installs[name]=dict(notebook=checked["notebook"],entry=checked["entry"],updated=install["changed"],link=str(entry.readlink()))
    game = "field-c"
    dest = output/"game"
    with (output/"practice.log").open("x") as log:
        subprocess.run([sys.executable, project/"practice_notebook.py", project/installs["project"]["entry"], dest,
                        "--official",kit,"--game",game,"--minutes",".5","--practice-date",DATE.isoformat(),
                        "--practice-seed-salt",SALT,"--reuse-tool-catalog","--hash-frames"],check=True,cwd=project,stdout=log,stderr=subprocess.STDOUT)
    run=read(dest/"practice.json")
    assert run["notebook_sha256"]==tag["notebook"] and run["game"]==game and run["steps"]==149 and run["agent_errors"]==run["refused"]==run["dropped"]==0
    original=camera/"candidate/games"/game
    def turns(folder):
        return [(r["frame"],r["image_sha256"],r["tool"],r["params"]) for r in map(json.loads,(folder/"turns.jsonl").read_bytes().splitlines())]
    assert turns(dest)==turns(original) and read(original/"practice.json")["seed"]==run["seed"]
    report=dict(**tag,installs=installs,game=game,seed=run["seed"],identical_decisions_and_pictures=run["steps"])
    write(output/"installed-entry.json",report)
    pack(output)
    print(game,run["steps"],"matching public decisions and pictures")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("project","kit","camera","output"):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    run(**vars(p.parse_args()))
