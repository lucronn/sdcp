"""Fetch the public selection and play its ordinary workspace entry on the verified opening."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def turns(folder):
    return [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]


def run(project, hidden, output, *, release=HERE.parent/"release.json"):
    output.mkdir(parents=True)
    official=run_path(str(BENCH/"submission-output/sync_notebook.py"))
    pin=read(release)
    public=official["selected_release"](include_source=True)
    assert all(public[k]==pin[k] for k in ("release","notebook","source"))
    results={}
    for name,workspace in (("fresh",output/"fresh"),("project",project)):
        updated=official["sync"](workspace)
        verified=official["sync"](workspace,check=True)
        link=workspace/verified["entry"]
        assert link.is_symlink() and link.readlink()==Path("by-sha256")/(pin["notebook"]+".ipynb")
        assert updated["notebook"]==verified["notebook"]==sha256(link.read_bytes()).hexdigest()==pin["notebook"]
        results[name]=dict(notebook=verified["notebook"],updated=updated["changed"],entry=verified["entry"],link=link.readlink().as_posix())
    book=project/results["project"]["entry"]
    with (output/"practice.log").open("w") as log:
        subprocess.run([sys.executable,project/"practice_notebook.py",book,output/"game","--official",hidden/"kit","--games","warehouse",
                        "--minutes",".2","--practice-date","2028-07-20","--practice-seed-salt","covered-square-13","--reuse-tool-catalog","--hash-frames"],
                       cwd=project,stdout=log,stderr=subprocess.STDOUT,check=True)
    camera,normal=turns(hidden/"camera"),turns(output/"game")
    assert len(camera)==len(normal)==59
    assert all(all(a[k]==b[k] for k in ("frame","tool","params","image_sha256")) for a,b in zip(camera,normal,strict=True))
    run=read(output/"game/practice.json")
    ref=read(hidden/"result.json")
    assert run["notebook_sha256"]==pin["notebook"] and run["seed"]==ref["seed"] and not any(run[k] for k in ("agent_errors","refused","dropped"))
    results.update(release=pin["release"],notebook=pin["notebook"],source=pin["source"],identical_decisions_and_pictures=len(normal),
                   pictured_finish_s=ref["raw_camera"]["win"]["seconds"],first_win_sha256=ref["raw_camera"]["win"]["after"])
    (output/"installed-entry.json").write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("project","hidden","output"):
        p.add_argument(name,type=Path)
    p.add_argument("--release",type=Path,default=HERE.parent/"release.json")
    args=p.parse_args()
    run(args.project.resolve(),args.hidden.resolve(),args.output.resolve(),release=args.release.resolve())
