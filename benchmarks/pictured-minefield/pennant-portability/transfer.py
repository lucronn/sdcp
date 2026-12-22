"""Compare visible control targets and their timing on the two live board-F wins."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pennant"))
from measure import Game


def target(turn):
    if turn["tool"]=="skip":
        return ("skip",)
    x,y=turn["params"]["x"],turn["params"]["y"]
    if 200<=x<300 and 630<=y<670:
        return ("flag button",)
    if 600<=x<700 and 630<=y<670:
        return ("help button",)
    assert 210<=x<690 and 140<=y<620
    return ("board", (y-140)//48, (x-210)//48)


def result():
    mac=Game(HERE.parent/"pennant/mac/f/trial")
    linux=Game(HERE/"linux/f/trial")
    assert mac.practice["seed"]==linux.practice["seed"]
    pairs=list(zip(mac.turns,linux.turns,strict=True))
    assert all(a["frame"]==b["frame"] for a,b in pairs)
    return dict(seed=linux.practice["seed"], mac_notebook=mac.practice["notebook_sha256"],
        linux_notebook=linux.practice["notebook_sha256"], decisions=len(pairs),
        same_tool_and_coordinates=sum(a["tool"]==b["tool"] and a["params"]==b["params"] for a,b in pairs),
        same_tool_and_visible_target=sum(target(a)==target(b) for a,b in pairs),
        board_clicks=sum(target(a)[0]=="board" for a,b in pairs))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    r=result()
    p=HERE/"transfer.json"
    if args.write: p.write_text(json.dumps(r,indent=2)+"\n")
    else: assert r==json.loads(p.read_bytes())
    print(r)
