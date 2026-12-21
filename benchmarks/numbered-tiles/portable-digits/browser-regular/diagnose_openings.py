"""Replay the original opening JPEGs through both notebooks and inspect their individual tile reads."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from hashlib import sha256

from board_profile import NAMES, stage

CONTROLS="Click on a tile to slide it towards the hole."
GOAL="Slide the tiles into numerical order from the top left, with the hole in the bottom right corner."


def actor(modules, sdk, picture, width):
    sys.path[:0]=[str(modules),str(sdk)]
    from PIL import ImageFont
    from gga.protocol import Observation
    from agent import Agent,game_thumbnail,ordered_board,ordered_grids,slide_number
    data=picture.read_bytes()
    info=dict(controls=CONTROLS,description=GOAL,width=width,height=700,fps=20,grid_frames=4)
    action=Agent().step(Observation(data,.6,info,held={},last_action={},frame=12),None)
    image=game_thumbnail(data,width)
    grids=[]
    for grid in ordered_grids(image):
        xs,ys=grid;half=round(.36*min(xs[1]-xs[0],ys[1]-ys[0]))
        board=ordered_board(image,grid)
        cells=[slide_number(image.crop((x-half,y-half,x+half,y+half)),len(xs)) for y in ys for x in xs]
        grids.append(dict(xs=xs,ys=ys,cells=cells,accepted=board))
    loaded=[]
    for name in NAMES:
        try:
            ImageFont.truetype(name,40)
        except OSError:
            continue
        loaded.append(name)
    return dict(action={"tool":action.tool,"params":action.params},grids=grids,available_fonts=loaded)


def diagnose(root):
    assert sys.platform=="linux"
    identity=json.loads((root/"frozen.json").read_bytes())
    results={}
    with TemporaryDirectory() as temp:
        work=Path(temp)
        empty=work/"minimal";(empty/"fonts").mkdir(parents=True)
        stages={}
        for role in ("parent","candidate"):
            book=root/(role+".ipynb")
            assert sha256(book.read_bytes()).hexdigest()==identity[role]
            modules=stage(book,work/role)
            helper=next(c for c in json.loads(book.read_bytes())["cells"] if c["id"]=="native-helpers")
            subprocess.run([sys.executable,"-c","".join(helper["source"])],cwd=modules,check=True,stdout=subprocess.DEVNULL)
            assert len(list(modules.glob("*.so")))==6
            stages[role]=modules
        for side,width in ((3,840),(4,800)):
            original=root/f"development/candidate-{side}"
            first=json.loads((original/"turns.jsonl").read_bytes().splitlines()[0])
            picture=original/"pictures"/(first["jpeg"]+".jpg")
            assert sha256(picture.read_bytes()).hexdigest()==first["jpeg"]
            measured={}
            for role,modules in stages.items():
                for profile in ("minimal","ordinary"):
                    env=dict(os.environ,PYTHONPATH="")
                    if profile=="minimal":
                        env.update(XDG_DATA_DIRS=str(empty),XDG_DATA_HOME=str(empty))
                    reading=json.loads(subprocess.check_output([sys.executable,Path(__file__).resolve(),
                        "--worker",modules,root/"sdk",picture,str(width)],cwd=modules,env=env))
                    if profile=="minimal":
                        assert not reading["available_fonts"]
                        if role=="parent":
                            assert reading["action"]==first["action"]
                    else:
                        assert "DejaVuSans.ttf" in reading["available_fonts"]
                    for grid in reading["grids"]:
                        if len(grid["cells"])==side*side:
                            grid["correct_cells"]=sum(a==b for a,b in zip(grid["cells"],first["board"]))
                            grid["incorrect_cells"]=sum(a is not None and a!=b for a,b in zip(grid["cells"],first["board"]))
                            grid["unread_cells"]=grid["cells"].count(None)
                    measured[role+"-"+profile]=reading
            results[str(side)]=dict(jpeg=first["jpeg"],original=first["board"],original_action=first["action"],profiles=measured)
    return results


if __name__=="__main__":
    if sys.argv[1:2]==["--worker"]:
        print(json.dumps(actor(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]),int(sys.argv[5]))))
    else:
        root=Path(sys.argv[1]).resolve()
        result=diagnose(root)
        (root/"fresh-profile-diagnostic.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps({side:{k:[(g.get("correct_cells"),g.get("unread_cells"),g.get("incorrect_cells")) for g in v["grids"]]
                          for k,v in r["profiles"].items()} for side,r in result.items()}))
