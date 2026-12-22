"""Verify that a new organizer camera after a completed round clears the result cache."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def observations(game):
    packets=json.loads((game/"pictures.json").read_bytes())
    turns=[json.loads(s) for s in (game/"turns.jsonl").read_bytes().splitlines()]
    for packet,turn in zip(packets,turns,strict=True):
        data=(game/"pictures"/(packet["image"]+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==turn["image_sha256"]==packet["image"]
        yield (SimpleNamespace(info=packets[0]["info"],elapsed_s=turn["seconds"],image=data,last_action=turn["previous"]),
               (turn["tool"],turn["params"]))


def compare(source, book, completed, later):
    pin=sha256(book.read_bytes()).hexdigest()
    assert json.loads((completed/"practice.json").read_bytes())["notebook_sha256"]==pin
    cells={c["id"]:"".join(c["source"]) for c in json.loads(book.read_bytes())["cells"]}
    for module in ("corridor","agent"):
        assert cells[module]==f"%%writefile {module}.py\n"+(source/(module+".py")).read_text()
    sys.path.insert(0,str(source))
    from corridor import CorridorPlayer
    from agent import game_thumbnail
    player=CorridorPlayer()
    for obs, recorded in observations(completed):
        assert player.decide(obs,game_thumbnail)==recorded
    assert player.result_jpeg is not None
    cached=sha256(player.result_jpeg).hexdigest()
    fresh, _=next(observations(later))
    actual=player.decide(fresh,game_thumbnail)
    expected=CorridorPlayer().decide(fresh,game_thumbnail)
    assert player.result_jpeg is None and actual==expected and actual[0]=="sequence"
    return {"notebook":pin,"finished_camera":cached,"new_camera":sha256(fresh.image).hexdigest(),
            "new_round_from":later.name,"decision_after_result":actual,"decision_from_new_player":expected}


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for field in ("source","book","completed","later"):parser.add_argument(field,type=lambda x:Path(x).resolve())
    print(json.dumps(compare(**vars(parser.parse_args())),indent=2))
