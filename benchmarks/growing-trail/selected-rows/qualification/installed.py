"""Install the public selection and play the last remapped game through the normal practice command."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

from circuit import BENCH, DATE, HERE, SALT, read, write
sys.path.insert(0, str(BENCH / "submission-output"))
from sync_notebook import selected_release, sync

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
    print(game,run["steps"],"matching public decisions and pictures")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("project","kit","camera","output"):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    run(**vars(p.parse_args()))
