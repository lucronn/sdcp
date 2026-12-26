"""Build from published source on Linux and play the independent original game."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from build import build, HERE, BENCH


def native(root):
    root.mkdir()
    previous=root/"previous"
    pins=json.loads((HERE.parent/"package.json").read_bytes())
    pins["release"]="flapping-gap-trial"
    stage=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(previous,notebook_release=pins,keep_source_archive=True)
    kit=previous/"kit"
    candidate=root/"candidate"
    result=build(previous/"practice-source.tar.gz",kit,candidate)
    if result!=json.loads((HERE/"package.json").read_bytes()):
        raise ValueError("Linux build differs from the frozen package")
    prepare=run_path(str(HERE.parent/"prepare.py"))["prepare"]
    fixture=root/"fixture"
    prepare("transfer",kit,fixture,860,640)
    for name,participant,source in (("previous",previous,previous/"source"),
                                    ("revised",candidate,candidate/"installed")):
        out=root/("game-"+name)
        subprocess.run([sys.executable,BENCH/"unfamiliar-paddle/play.py",source,fixture,
                        participant/"sdcp-contest.ipynb",out,"course","--minutes",".5","--day","2031-03-14",
                        "--seed-salt","flight-last-independent-v4"],check=True)
        info=json.loads((out/"practice.json").read_bytes())
        if info["steps"]!=149 or any(info[k] for k in ("agent_errors","refused","dropped")):
            raise ValueError(f"Incomplete Linux game: {name}")
        frames=json.loads((out/"pictures.json").read_bytes())
        # Retain unaltered printed-score pictures from equally spaced times and the final turn.
        sample=root/"observed"/name
        sample.mkdir(parents=True)
        marks=[]
        for r in frames[::10]+[frames[-1]]:
            key=r["image"]
            image=(out/"pictures"/(key+".jpg")).read_bytes()
            if sha256(image).hexdigest()!=key:
                raise ValueError("Published sample differs from the original")
            (sample/f'{r["frame"]:04}.jpg').write_bytes(image)
            marks.append({"frame":r["frame"],"jpeg":key})
        (sample/"samples.json").write_text(json.dumps(marks,indent=2)+"\n")
    sys.path.insert(0,str(HERE.parent))
    from receipts import archive
    archive(root,{"previous":"game-previous","revised":"game-revised"},root/"linux-flight.tar.gz")

if __name__=="__main__":
    native(Path(sys.argv[1]).resolve())
