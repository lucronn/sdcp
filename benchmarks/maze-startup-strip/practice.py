"""Play the two dated openings sequentially, reversing participant order for the second pair."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from retain import retain

HERE = Path(__file__).resolve().parent


def play(project, official, book, target, day):
    sys.path[:0] = [str(project),str(official)]
    import practice_notebook
    args=SimpleNamespace(notebook=book,output=target,games="blarglike",minutes=.5,
                         practice_date=date.fromisoformat(day),hash_frames=True,
                         maze_motion=True,profile_decisions=True,reuse_tool_catalog=True)
    practice_notebook.practice(args,official)


def series(host, project, official, parent, trial, root, packer, identity=HERE/"identity.json"):
    root.mkdir(parents=True,exist_ok=True)
    ids=json.loads(identity.read_bytes())
    books={"parent":parent,"candidate":trial}
    assert all(sha256(file.read_bytes()).hexdigest()==ids[role] for role,file in books.items())
    order=["parent","candidate"] if host=="mac" else ["candidate","parent"]
    for label,day in (("july","2026-07-23"),("september","2026-09-16")):
        for role in order:
            name=host+"-"+label+"-"+role
            target=root/name
            if not (target/"practice.json").is_file():
                with (root/(name+".log")).open("xb") as log:
                    subprocess.run([sys.executable,"-B",__file__,"play",project,official,books[role],target,day],
                                   stdout=log,stderr=subprocess.STDOUT,check=True)
            receipt=json.loads((target/"practice.json").read_bytes())
            assert receipt["notebook_sha256"]==ids[role] and receipt["practice_date"]==day
            subprocess.run([sys.executable,"-B",packer,root/"games",target],check=True)
            retain(target,root/"games")
            print(name,receipt["game_s"],receipt["steps"],receipt["displayed_peak"],flush=True)
        order.reverse()


if __name__=="__main__":
    if sys.argv[1]=="play":
        play(*map(Path,sys.argv[2:6]),sys.argv[6])
    else:
        series(sys.argv[1],*map(Path,sys.argv[2:]))
