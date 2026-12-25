"""Hold the notebook and reflected playing surface fixed and exchange the two side labels."""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from courts import CONTROLS, PADDLE, PINS, RALLY
from runpy import run_path


def exchanged_controls():
    opposite = {"left": "right", "right": "left"}
    return re.sub(r"\b(left|right)\b", lambda match: opposite[match[0]], CONTROLS)


def run(root, games, source, book):
    identity=PINS["trial"]["notebook"]
    assert sha256(book.read_bytes()).hexdigest()==identity
    root.mkdir()
    reference=games/"kit-mirrored-inverted"
    kit=root/"kit"
    shutil.copytree(reference,kit,ignore=shutil.ignore_patterns("__pycache__"))
    registry=kit/"games.json"
    config=json.loads(registry.read_bytes())
    court=config["games"]["court_b"]
    assert court["controls"]==CONTROLS
    court["controls"] = exchanged_controls()
    registry.write_text(json.dumps(config)+"\n")
    game=root/"exchanged-labels"
    with (root/"game.log").open("x") as log:
        subprocess.run([sys.executable,PADDLE/"play.py",source,kit,book,game,"court_b",
                        "--minutes","1","--day","2028-04-22","--seed-salt","mirrored-court-selection",
                        "--profile-decisions"],stdout=log,stderr=subprocess.STDOUT,check=True)
    assert (kit/"assets/pong.html").read_bytes()==(reference/"assets/pong.html").read_bytes()


def compare(correct, control, *, allow_incomplete=False):
    score=run_path(str(RALLY/"audit.py"))["score"]
    pair={role:score(folder,PINS["trial"]["notebook"],dark_ink=True)
          for role,folder in (("correct",correct),("exchanged",control))}
    a,b=pair.values()
    assert a["opening"]==b["opening"] and a["seed"]==b["seed"] and a["complete"]
    if not allow_incomplete:
        assert b["complete"], "The control camera missed a scheduled turn"
    briefs=[json.loads((f/"pictures.json").read_bytes())[0]["info"] for f in (correct,control)]
    assert briefs[0].pop("controls") == CONTROLS
    assert briefs[1].pop("controls") == exchanged_controls()
    assert briefs[0]==briefs[1]
    return pair


if __name__=="__main__":
    if sys.argv[1]=="play":
        run(*(Path(v) for v in sys.argv[2:]))
    else:
        correct,control,out=map(Path,sys.argv[2:])
        out.write_text(json.dumps(compare(correct,control),indent=2)+"\n")
