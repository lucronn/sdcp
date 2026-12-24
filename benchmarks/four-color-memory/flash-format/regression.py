"""Compare the original explicit-rule run to the same board and seed with the trial."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from measure import HERE, evaluate, read, read_game


def compare(left, right):
    builds = read(HERE/"builds.json")
    runs = []
    completed = {}
    for role, path in (("release",left),("trial",right)):
        frames, turns, practice = read_game(path)
        for key in {key for _,key in frames}:
            assert sha256((path/"pictures"/(key+".jpg")).read_bytes()).hexdigest()==key
        assert practice["notebook_sha256"]==builds[role]["notebook"]
        goal = read(path/"pictures.json")[0]["info"]["description"]
        completed[role] = evaluate(path,"development",role,read(HERE/"labels.json"),builds,goal)["completed"]
        runs.append((frames,[(r["tool"],r["params"]) for r in turns],practice["seed"]))
    old,new = runs
    assert old[2]==new[2]
    return dict(seed=old[2],completed=completed,frames=len(old[0]),matching_frames=sum(a==b for a,b in zip(old[0],new[0],strict=True)),
                controls=len(old[1]),matching_controls=sum(a==b for a,b in zip(old[1],new[1],strict=True)))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("selected",type=Path)
    cli.add_argument("trial",type=Path)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    result=compare(args.selected,args.trial)
    dest=HERE/"regression.json"
    if args.write:
        dest.write_text(json.dumps(result,indent=2)+"\n")
    else:
        assert read(dest)==result
    print(result)
