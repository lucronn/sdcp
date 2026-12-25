"""Play both releases with the real organizer. Read each outcome from the delivered camera."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from build import BENCH, HERE, OPTICS, PARENT, read

sys.path.insert(0,str(OPTICS.parents[1]/"word-shapes"))
import games
from pack_games import pack

DIMS = (1512,982,"2029-11-10","desktop-printed-controls")
CASES = {"unique": (("Close Panel","Clone Panel"),DIMS), "duplicate": (("Close Panel","Close Panel"),DIMS)}
BRIEF = 'Click the button labeled "Close Panel" to start. Click the colored pads in order.'


def prepare(board):
    registry=board/"games.json"
    info=read(registry)
    game=info["games"]["memory"]
    assert game["controls"]=="Click Close Panel to start. Click the colored pads in order."
    game["controls"]=BRIEF
    registry.write_text(json.dumps(info,indent=2)+"\n")
    html=board/"assets"/game["entry"]
    page=html.read_text()
    assert page.count("</head>")==1
    html.write_text(page.replace("</head>",'<style>button{font:400 22px "Times New Roman",serif !important}</style></head>'))


def score(root,kit,pins):
    from kaggle_evaluation.core.relay import Client
    titles=games.labels() | read(games.REFERENCE.parents[1]/"headings.json") | read(games.SELECTED.parent/"headings.json")
    titles.update(read(games.REFERENCE/"full-headings.json"))
    titles.update(read(OPTICS/"headings.json"))
    results={}
    for case in CASES:
        pair={}
        for role in pins:
            folder=root/case/role
            with patch.object(games.audit_camera,"controls_for",return_value=BRIEF):
                data=games.audit_camera.registered_case(folder,"easy",role,titles,pins,serialize=Client().serialize_request)
            turns=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
            practice=read(folder/"practice.json")
            pair[role]=dict(seed=data["seed"],opening=data["opening"],rounds=data["completed"],pictures=data["frames"],
                            turns=data["decisions"],clicks=sum(t["tool"]=="click" for t in turns),first=turns[0]["tool"],
                            first_point=turns[0]["params"], errors={k:practice[k] for k in ("agent_errors","refused","dropped")},
                            camera=data)
        assert len({(r["seed"],r["opening"]) for r in pair.values()})==1
        results[case]=pair
    return results


def run(root,kit,previous,trial,out,offline=None, *, clipped=False):
    parent, candidate = (HERE, HERE/"clipped-label") if clipped else (PARENT, HERE)
    pins={"previous": read(parent/"candidate.json"),"trial": read(candidate/"candidate.json")}
    games.run(root,kit,previous,trial,offline,fixtures=CASES,builds=pins,prepare_board=prepare)
    pack(root,out/"game-cameras.tar.gz",CASES)
    sys.path.insert(0,str(kit))
    results=score(root,kit,pins)
    (out/"games.json").write_text(json.dumps(results,indent=2)+"\n")
    return results


if __name__=="__main__":
    clipped=sys.argv[-1]=="--clipped"
    if clipped:
        sys.argv.pop()
    run(*(Path(v).resolve() for v in sys.argv[1:]),clipped=clipped)
