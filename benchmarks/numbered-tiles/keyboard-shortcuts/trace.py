"""Replay the actual trial camera and report the board where the remaining route changed."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import sys


def replay(game, source, kit):
    sys.path[:0] = [str(source),str(kit)]
    import agent
    pin = json.loads((Path(__file__).parent/"builds.json").read_bytes())["trial"]
    if sha256((source/"agent.py").read_bytes()).hexdigest()!=pin["agent"]:
        raise ValueError("Trial route implementation differs from the frozen notebook")
    turns = [json.loads(line) for line in (game/"turns.jsonl").read_text().splitlines()]
    pictures = json.loads((game/"pictures.json").read_bytes())
    player = agent.OrderedPuzzle(keyboard=True)
    search = agent.shorter_slide_tail
    changes = []
    stored_info = None

    def observe(board, side, adjacent, limit, budget):
        result = search(board,side,adjacent,limit,budget)
        if budget==1200 and result is not None:
            path=list(board)
            for cell in result:
                blank=path.index(0)
                if cell not in adjacent[blank]:
                    raise ValueError("Claimed shortcut contains a nonadjacent move")
                path[blank],path[cell] = path[cell],path[blank]
            if path!=[*range(1,len(board)),0] or len(result)>=limit:
                raise ValueError("Claimed shortcut does not shorten a complete finish")
            changes.append(dict(frame=view["frame"],seconds=view["seconds"],picture=view["image"],
                                board=list(board),old_moves=limit,new_moves=len(result)))
        return result

    with patch.object(agent,"shorter_slide_tail",observe):
        for turn,view in zip(turns,pictures,strict=True):
            if view["info"] is not None:
                stored_info=view["info"]
            key=view["image"]
            raw=(game/"pictures"/(key+".jpg")).read_bytes()
            if sha256(raw).hexdigest()!=key or (view["frame"],key)!=(turn["frame"],turn["image_sha256"]):
                raise ValueError("The decision and the camera image do not match")
            obs=SimpleNamespace(info=stored_info,frame=view["frame"],last_action=turn["previous"])
            image=agent.game_thumbnail(raw,min(stored_info["width"],1024))
            action=player.decide(image,obs)
            if action!=(turn["tool"],turn["params"]):
                raise ValueError(f"Trial action differs at frame {turn['frame']}")
    return {"matching_decisions":len(turns),"shorter_routes":changes}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("game","source","kit","output"):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    a=cli.parse_args()
    result=replay(a.game,a.source,a.kit)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print(a.game.parent.name, result["matching_decisions"],[(r["seconds"],r["old_moves"],r["new_moves"]) for r in result["shorter_routes"]])
