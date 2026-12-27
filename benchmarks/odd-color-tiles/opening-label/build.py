"""Replace the first color player's menu reader and keep its board comparison intact."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BASE=HERE.parent


def modify(color,builder):
    old='''            from agent import locate_game_label
            point = next((hit for word in ("Play today's puzzle", "Play", "Start")
                          if (hit := locate_game_label(image,word)) is not None), None)
'''
    new='''            from menu_label import start_button
            point = start_button(image)
'''
    anchor="            code_cell('odd-color',"
    if color.count(old)!=1 or builder.count(anchor)!=1:
        raise ValueError("Unexpected parent sources")
    cell="            code_cell('menu-label', '%%writefile menu_label.py\\n' + Path(__file__).with_name('menu_label.py').read_text(encoding='utf-8')),\n"
    return color.replace(old,new),builder.replace(anchor,cell+anchor)


def build(archive,kit,dest):
    pins=json.loads((BASE/"package.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest()!=pins["source"]:
        raise ValueError("Expected the first color source archive")
    with tarfile.open(archive) as source:
        color,builder=modify(*(source.extractfile(n).read().decode() for n in ("odd_color.py","build_submission.py")))
    with TemporaryDirectory() as loc:
        tmp=Path(loc)
        (tmp/"odd_color.py").write_text(color)
        (tmp/"build_submission.py").write_text(builder)
        method=run_path(str(BASE.parent/"flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
        return method(archive,kit,dest,base=BASE,updates={tmp/"odd_color.py":"odd_color.py",
               tmp/"build_submission.py":"build_submission.py",HERE/"menu_label.py":"menu_label.py",
               HERE/"test_menu_label.py":"tests/test_menu_label.py"})


if __name__=="__main__":
    print(json.dumps(build(*(Path(s).resolve() for s in sys.argv[1:])),indent=2))
