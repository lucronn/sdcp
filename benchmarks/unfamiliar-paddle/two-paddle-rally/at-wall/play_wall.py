"""Play the frozen wall-reader comparisons with isolated organizer processes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def play(root, earlier, source, previous, trial):
    pins=json.loads((HERE/"pins.json").read_bytes())
    for role,book in (("previous",previous),("trial",trial)):
        assert sha256(book.read_bytes()).hexdigest()==pins[role]
    kit=root/"kit-new"
    shutil.copytree(earlier/"kit-wide",kit,ignore=shutil.ignore_patterns("__pycache__"))
    registry=kit/"games.json"
    data=json.loads(registry.read_bytes())
    data["default_viewport"]=[1024,720]
    registry.write_text(json.dumps(data)+"\n")
    jobs=[("standard-trial",earlier/"kit-standard","2028-04-19",trial),
          ("wide-trial",earlier/"kit-wide","2028-04-20",trial),
          ("new-previous",kit,"2028-04-21",previous),("new-trial",kit,"2028-04-21",trial)]
    def one(job):
        name,kit,day,book=job
        with (root/(name+".log")).open("x") as log:
            subprocess.run([sys.executable,HERE.parents[1]/"play.py",source,kit,book,root/name,"court_b",
                            "--minutes","1","--day",day,"--seed-salt","two-paddle-rally","--profile-decisions"],
                           stdout=log,stderr=subprocess.STDOUT,check=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(one,jobs))


if __name__=="__main__":
    play(*(Path(v).resolve() for v in sys.argv[1:]))
