"""Compare a single additional run of the previous notebook with its own first run."""
import json
from pathlib import Path
from runpy import run_path
import sys
from measure import HERE,read,score,template

def compare(live, repeat, sdk, source, out):
    sys.path[:0] = [str(sdk),str(source)]
    reader = run_path(str(HERE.parent/"portable-digits/browser-regular/original_fixture.py"))
    reference = template(live,3,reader)
    original, repeated = [parent/"3-click-selected" for parent in (live,repeat)]
    summary,moves = score(repeated,3,"click","selected",reference,reader)
    a,b = [[json.loads(l) for l in (folder/"game/turns.jsonl").read_text().splitlines()] for folder in (original,repeated)]
    assert read(original/"game/practice.json")["notebook_sha256"]==summary["notebook"]
    changed = []
    actions = 0
    for x,y in zip(a,b,strict=True):
        assert x["frame"]==y["frame"]
        actions += (x["tool"],x["params"])==(y["tool"],y["params"])
        if x["image_sha256"]!=y["image_sha256"]:
            changed.append(x["frame"])
    result = dict(previous_notebook=summary["notebook"],turns=len(a),matching_actions=actions,
                  matching_pictures=len(a)-len(changed),different_picture_frames=changed,
                  repeat_won_s=summary["won_s"],confirmed_swaps=len(moves),faults=summary["faults"])
    trial = [json.loads(l) for l in (live/"3-click-trial/game/turns.jsonl").read_text().splitlines()]
    result["repeat_matches_trial_pictures"] = sum(
        (x["frame"],x["image_sha256"])==(y["frame"],y["image_sha256"]) for x,y in zip(b,trial,strict=True))
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(result)

if __name__=="__main__":
    compare(*(Path(s).resolve() for s in sys.argv[1:]))
