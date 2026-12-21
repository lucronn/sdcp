"""Read the 32 archived organizer pictures with the two frozen notebooks on Linux."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory


NAMES=("Arial.ttf","Arial Bold.ttf","Helvetica.ttc","LiberationSans-Regular.ttf",
       "LiberationSans-Bold.ttf","DejaVuSans.ttf","DejaVuSans-Bold.ttf")


def stage(notebook, target):
    cells=json.loads(notebook.read_bytes())["cells"]
    target.mkdir()
    for cell in cells:
        if cell.get("cell_type")!="code" or not cell["source"]:
            continue
        first,*code=cell["source"]
        if first.startswith("%%writefile "):
            name=first.strip().split(" ",1)[1]
            if Path(name).name!=name or not name.endswith(".py"):
                raise ValueError(f"Unexpected notebook module {name}")
            (target/name).write_text("".join(code))
    return target


def worker(path, pictures):
    sys.path.insert(0,str(path))
    from PIL import Image, ImageFont
    from agent import OrderedPuzzle, game_thumbnail, ordered_board, ordered_grids
    player = OrderedPuzzle()
    reader = (player.read_number,) if hasattr(player, "read_number") else ()
    fonts={}
    for name in NAMES:
        try:
            fonts[name]=str(ImageFont.truetype(name,40).path)
        except OSError:
            fonts[name]=None
    readings={}
    files = sorted(pictures.glob("*.jpg"))
    for file in files + files:
        data=file.read_bytes()
        assert sha256(data).hexdigest()==file.stem
        with Image.open(file) as original:
            width=min(original.width,1024)
        screen=game_thumbnail(data,width)
        positions=[(grid,value) for grid in ordered_grids(screen)
                   if (value:=ordered_board(screen,grid,*reader)) is not None]
        value=None
        if positions:
            grid,baseline=positions[0]
            if all(v==baseline and all(abs(a-b)<=2 for a,b in zip(grid[0]+grid[1],other[0]+other[1]))
                   for other,v in positions[1:]):
                value=baseline
        if file.stem in readings:
            assert readings[file.stem] == value
        readings[file.stem]=value
    print(json.dumps(dict(fonts=fonts,readings=readings)))


def measure(study, parent, candidate, *, require_linux=True):
    if require_linux and sys.platform!="linux":
        raise ValueError("Run the registered font profiles on Linux")
    identity=json.loads((study/"frozen.json").read_bytes())
    assert sha256(parent.read_bytes()).hexdigest()==identity["parent"]
    assert sha256(candidate.read_bytes()).hexdigest()==identity["candidate"]
    bundle=study/"original-boards.tar.gz"
    assert sha256(bundle.read_bytes()).hexdigest()=="9488083532d004180e790e589b7760990f009f0133902555678ad1a574abd31a"
    with TemporaryDirectory() as temp:
        work=Path(temp)
        pictures=work/"photographs";pictures.mkdir()
        fonts=work/"minimal";(fonts/"fonts").mkdir(parents=True)
        with tarfile.open(bundle) as source:
            oracle=json.load(source.extractfile("boards.json"))
            for row in oracle:
                name=row["jpeg"]+".jpg"
                pixels=source.extractfile(name).read()
                assert sha256(pixels).hexdigest()==row["jpeg"]
                (pictures/name).write_bytes(pixels)
        assert len(oracle)==len({r["jpeg"] for r in oracle})==32
        assert sum(r["reserved"] for r in oracle)==8
        summary={}
        for role,book in (("parent",parent),("candidate",candidate)):
            modules=stage(book,work/role)
            helper=next(c for c in json.loads(book.read_bytes())["cells"] if c["id"]=="native-helpers")
            subprocess.run([sys.executable,"-c","".join(helper["source"])],cwd=modules,check=True,stdout=subprocess.DEVNULL)
            assert len(list(modules.glob("*.so")))==6
            for profile in (("ordinary","minimal") if require_linux else ("ordinary",)):
                env=os.environ.copy()
                if profile=="minimal":
                    env.update(XDG_DATA_DIRS=str(fonts),XDG_DATA_HOME=str(fonts))
                measured=json.loads(subprocess.check_output([sys.executable,Path(__file__).resolve(),"--worker",modules,pictures],
                                                            env=env,cwd=modules,text=True))
                if require_linux:
                    if profile=="minimal":
                        assert not any(measured["fonts"].values()),measured["fonts"]
                    else:
                        assert measured["fonts"]["DejaVuSans.ttf"] and measured["fonts"]["DejaVuSans-Bold.ttf"]
                rows=[]
                for ref in oracle:
                    value=measured["readings"][ref["jpeg"]]
                    status="unread" if value is None else "exact" if value==ref["board"] else "incorrect"
                    rows.append(dict(host=ref["host"],seed=ref["seed"],position=ref["position"],
                                     reserved=ref["reserved"],jpeg=ref["jpeg"],read=value,status=status))
                summary[role+"-"+profile]=dict(fonts=measured["fonts"], rows=rows,
                    **{label:sum(row["status"]==label for row in rows) for label in ("exact","incorrect","unread")})
    report=dict(machine=platform.machine(),os=platform.system(),python=platform.python_version(),profiles=summary)
    if require_linux:
        report["met_archive_criteria"]=all(p["exact"]==32 for p in summary.values())
    return report


if __name__=="__main__":
    if sys.argv[1:2]==["--worker"]:
        worker(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        cli=argparse.ArgumentParser(description=__doc__)
        for name in ("study","parent","candidate","output"):
            cli.add_argument(name,type=Path)
        cli.add_argument("--mac-control",action="store_true")
        args=cli.parse_args()
        result=measure(args.study.resolve(),args.parent.resolve(),args.candidate.resolve(),require_linux=not args.mac_control)
        args.output.write_text(json.dumps(result,indent=2)+"\n")
        print({k:(v["exact"],v["incorrect"],v["unread"]) for k,v in result["profiles"].items()})
