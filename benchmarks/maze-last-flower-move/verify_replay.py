"""Check each original rescue call was reached through the real photographed navigator state."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from bench import digest

role=sys.argv[1]
runtime,official,capture=map(Path,sys.argv[2:])
ids=json.loads(Path(__file__).with_name("identity.json").read_bytes())
assert sha256((runtime/"agent.py").read_bytes()).hexdigest()==ids[role+"_agent"]
sys.path[:0]=[str(runtime),str(official)]
import agent

native=agent.rescue_flower
observed=[]
def measured(cells,player,stairs,charge,headings,**options):
    answer=native(cells,player,stairs,charge,headings,**options)
    observed.append(dict(cells="".join(cells),player=player,stairs=stairs,charge=charge,
                         headings=json.loads(json.dumps(list(headings.items()))),options=options,result=answer))
    return answer
agent.rescue_flower=measured
nav=agent.DungeonNavigator()
answers=[]
calls=[]
pictures={}
for row in map(json.loads,(capture/"navigator.jsonl").read_text().splitlines()):
    image=row["image"]
    if image not in pictures:
        data=(capture/"pictures"/(image+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==image
        pictures[image]=data
    obs=SimpleNamespace(image=pictures[image],info=row["info"],frame=row["frame"],
                        elapsed_s=row["elapsed_s"],last_action=row["last_action"])
    observed.clear()
    reply=nav.step(obs,require_match=row["require_match"])
    action=None if reply is None else asdict(reply)
    assert action==row["returned"] and observed==row["rescue"],row["frame"]
    answers.append(action)
    calls.extend(observed)
print(json.dumps(dict(decisions=len(answers),pictures=len(pictures),calls=len(calls),
                      actions_sha256=digest(answers),reached_calls_sha256=digest(calls)),indent=2))
