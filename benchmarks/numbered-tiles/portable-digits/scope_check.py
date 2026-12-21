"""Check the unmodified code cells, the powers-of-two templates and the bundled decimal glyph pixels."""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from board_profile import stage


def templates(modules):
    sys.path.insert(0,str(modules))
    from agent import number_models
    rows=number_models(0)
    print(json.dumps({"models":len(rows),"sha256":sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()}))


def compare(root):
    identity=json.loads((root/"frozen.json").read_bytes())
    contents={}
    for role in ("parent","candidate"):
        path=root/(role+".ipynb")
        assert sha256(path.read_bytes()).hexdigest()==identity[role]
        contents[role]={cell["id"]:"".join(cell["source"]) for cell in json.loads(path.read_bytes())["cells"]}
    old,new=contents["parent"],contents["candidate"]
    assert new.keys()-old.keys()=={"numbered-tile-fonts"} and old.keys()<=new.keys()
    assert {name for name in old if old[name]!=new[name]}=={"agent"}
    signatures=[]
    for cells in [old,new]:
        tree=ast.parse(cells["agent"].split("\n",1)[1])
        for node in tree.body:
            if isinstance(node,ast.FunctionDef) and node.name=="number_models":
                node.body=[ast.Pass()]
        signatures.append(ast.dump(tree,include_attributes=False))
    assert signatures[0]==signatures[1]
    checks={}
    with TemporaryDirectory() as temp:
        work=Path(temp)
        empty=work/"empty";(empty/"fonts").mkdir(parents=True)
        stages={role:stage(root/(role+".ipynb"),work/role) for role in contents}
        for profile in ("minimal","ordinary"):
            env=os.environ.copy()
            if profile=="minimal":
                env.update(XDG_DATA_DIRS=str(empty),XDG_DATA_HOME=str(empty))
            readings=[json.loads(subprocess.check_output([sys.executable,Path(__file__).resolve(),"--templates",p],
                env=env,cwd=p,text=True)) for p in stages.values()]
            assert readings[0]==readings[1]
            checks[profile]=readings[0]
        sys.path.insert(0,str(stages["candidate"]))
        from PIL import ImageFont
        from numbered_tile_fonts import digit_font
        glyphs=0
        for name in ("DejaVuSans.ttf","DejaVuSans-Bold.ttf"):
            for size in (12,14,16,18,22,40):
                full=ImageFont.truetype(name,size)
                pocket=digit_font(name,size)
                for number in range(1,16):
                    text=str(number)
                    assert full.getbbox(text)==pocket.getbbox(text) and full.getlength(text)==pocket.getlength(text)
                    assert bytes(full.getmask(text))==bytes(pocket.getmask(text))
                    glyphs+=1
    return dict(unchanged_shared_cells=len(old)-1,shared_code_change="number_models",
                digit_rasters_matched=glyphs,powers_of_two=checks)


if __name__=="__main__":
    if sys.argv[1:2]==["--templates"]:
        templates(Path(sys.argv[2]))
    else:
        print(json.dumps(compare(Path(sys.argv[1]).resolve()),indent=2))
