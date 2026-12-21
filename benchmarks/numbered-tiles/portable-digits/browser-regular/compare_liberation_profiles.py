"""Replay both failed first frames with individual real Linux font files visible to the frozen notebook."""
from hashlib import sha256
import json
import os
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory

from board_profile import stage
from PIL import ImageFont

def compare(root):
    book=root/"candidate.ipynb"
    sha=sha256(book.read_bytes()).hexdigest()
    assert sha==json.loads((root/"frozen.json").read_bytes())["candidate"]
    names=("LiberationSans-Regular.ttf","LiberationSans-Bold.ttf")
    source={name:Path(ImageFont.truetype(name,40).path) for name in names}
    results={}
    with TemporaryDirectory() as temp:
        work=Path(temp)
        modules=stage(book,work/"modules")
        cell=next(c for c in json.loads(book.read_bytes())["cells"] if c["id"]=="native-helpers")
        subprocess.run([sys.executable,"-c","".join(cell["source"])],cwd=modules,stdout=subprocess.DEVNULL,check=True)
        for label,visible in [("none",()),("regular",names[:1]),("bold",names[1:]),("both",names)]:
            profile=work/label
            fonts=profile/"fonts";fonts.mkdir(parents=True)
            for name in visible:
                copyfile(source[name],fonts/name)
            env=dict(os.environ,XDG_DATA_HOME=str(profile),XDG_DATA_DIRS=str(profile),PYTHONPATH="")
            boards={}
            for side,width in [(3,840),(4,800)]:
                original=root/f"live/candidate-{side}"
                row=json.loads((original/"turns.jsonl").read_bytes().splitlines()[0])
                picture=original/"pictures"/(row["jpeg"]+".jpg")
                result=json.loads(subprocess.check_output([sys.executable,root/"diagnose_openings.py","--worker",modules,root/"sdk",picture,str(width)],cwd=modules,env=env))
                assert set(result["available_fonts"])==set(visible)
                grid,=result["grids"]
                boards[str(side)]=dict(jpeg=row["jpeg"],observed=grid["cells"],expected=row["board"],first_action=result["action"],
                                      exact=grid["accepted"]==row["board"])
            results[label]=boards
    return dict(notebook=sha, fonts={name:sha256(path.read_bytes()).hexdigest() for name,path in source.items()},profiles=results)

if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    report=compare(root)
    (root/"liberation-opening-profiles.json").write_text(json.dumps(report,indent=2)+"\n")
    print({name:{k:(v["exact"],v["first_action"]["tool"]) for k,v in value.items()} for name,value in report["profiles"].items()})
