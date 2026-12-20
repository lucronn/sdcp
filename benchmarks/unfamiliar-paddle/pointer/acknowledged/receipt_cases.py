"""Replay an actual delayed paddle picture with alternative receipts and pointer positions."""
import json
from pathlib import Path
from types import SimpleNamespace
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from check_external import contents


def verify(runtime):
    from hashlib import sha256
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((runtime / "paddle.py").read_bytes()).hexdigest() == ids["candidate_paddle"]
    sys.path.insert(0, str(runtime))
    from paddle import PaddlePlayer
    from agent import game_thumbnail, component_boxes
    files = contents(HERE.parent / "qualified/mac/trial-mouse.tar.xz")
    history = json.loads(files["pictures.json"])
    actions = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    info = history[0]["info"]
    index = next(i for i,p in enumerate(history) if p["seconds"] == 14.2)
    packet, row = history[index], actions[index]
    strip = [(t,files["pictures/"+key+".jpg"]) for t,key in packet["recent"]]
    x, y = row["params"]["x"], row["params"]["y"]
    assert row["tool"] == "move" and packet["held"]["pointer"] == [x, y]
    positive = row["previous"]
    cases = [
        ("acknowledged destination", positive, [x,y], "skip"),
        ("missing receipt", {}, [x,y], "move"),
        ("rejected move", dict(positive,ok=False), [x,y], "move"),
        ("dropped move", dict(positive,dropped=True), [x,y], "move"),
        ("interrupted move", dict(positive,replaced=True), [x,y], "move"),
        ("different held pointer", positive, [x-12,y], "move"),
        ("next observation after skip", dict(positive,tool="skip"), [x,y], "move"),
    ]
    result = {}
    for label, receipt, pointer, expected in cases:
        obs = SimpleNamespace(frame=packet["frame"], elapsed_s=packet["seconds"], image=strip[-1][1], frames=strip,
                              held=dict(packet["held"],pointer=pointer), last_action=receipt, info=info)
        actual = PaddlePlayer(("bottom",())).decide(obs,game_thumbnail,component_boxes)
        assert actual == (expected, {} if expected=="skip" else {"x":x,"y":y})
        result[label] = actual[0]
    return dict(cases=result, picture=packet["image"], frame=packet["frame"])


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]).resolve()),indent=2))
