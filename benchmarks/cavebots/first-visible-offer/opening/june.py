"""Select the registered April arm and score a separate June pair."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import CASES, score, turn

CASES["june"] = ("2032-06-19", "cave-purchase-june19-v1", 90)


def select(april):
    scores = json.loads(april.read_bytes())["games"]
    def rank(arm):
        row = scores[arm]
        return len(row["purchases"]), row["excavated"], row["battle_s"], arm == "later"
    return max(("opening", "later"), key=rank)


def compare(root, april, source):
    sys.path.insert(0, str(source))
    selected_arm = select(april)
    pins = json.loads((HERE/"notebooks.json").read_bytes())
    selected_pin = json.loads((HERE.parent/"mac-april.json").read_bytes())["selected"]["notebook"]
    a,old = score(root/"selected", selected_pin, "june")
    b,new = score(root/selected_arm, pins[selected_arm], "june")
    assert old["seed"] == new["seed"] and old["unconfirmed_q"] == new["unconfirmed_q"] == 0
    pairs = list(zip(a,b,strict=True))
    changed = next(((x,y) for x,y in pairs if turn(x)!=turn(y)),None)
    first = None
    if changed:
        x,y = changed
        first = dict(frame=x["frame"], common_picture=x["image_sha256"]==y["image_sha256"],
                     selected=turn(x), variant=turn(y))
    return dict(map="june", conditions=CASES["june"], arm=selected_arm, selected=old, variant=new,
                different_controls=sum(turn(x)!=turn(y) for x,y in pairs),
                different_decision_pictures=sum(x["image_sha256"]!=y["image_sha256"] for x,y in pairs),
                first_different_move=first,
                first_different_picture=next((x["frame"] for x,y in pairs if x["image_sha256"]!=y["image_sha256"]),None))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("april",type=Path)
    cli.add_argument("--games",type=Path)
    cli.add_argument("--source",type=Path)
    args=cli.parse_args()
    if args.games is None:
        print(select(args.april))
    else:
        print(json.dumps(compare(args.games,args.april,args.source),indent=2))
