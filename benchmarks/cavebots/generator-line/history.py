"""Read full price lines at real inspection points while the original player reproduces its controls."""
from collections import Counter
from hashlib import sha256
from importlib import util
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"sampled-block-votes"))
from benchmark import installed, new_player
from build_read_diagnostic import pictures


def replay(original, candidate, recording, output):
    baseline=new_player(original)
    summary=json.loads((recording/"practice.json").read_bytes())
    paid={p["frame"]:p for p in summary["cave_builds"]["verified"]}
    counts=Counter()
    changed=[]
    tooltips,roles=original.cave_tooltip,original.cave_role

    def label(view,point,offset,samples):
        answer=tooltips(view,point,offset,samples)
        if samples is original.CAVE_SITE:
            counts["scheduled_site_checks"]+=1
            if answer is None:
                counts["no_site_heading"]+=1
                if candidate.cave_printed_generator(view,point):
                    counts["line_without_heading"]+=1
        if samples is original.CAVE_RECIPES:
            full=candidate.cave_printed_generator(view,point)
            counts["short_"+str(answer)]+=1
            if full:
                counts["full_"+str(answer)]+=1
            if obs.frame in paid:
                assert paid[obs.frame]["recipe"]==answer
                counts["paid_"+answer]+=1
                counts["paid_full_"+answer]+=int(full)
            if full and answer is None:
                x,y=point
                key=sha256(obs.image).hexdigest()
                name=f"{recording.name}-{obs.frame}.png"
                view.crop((max(0,x),max(0,y+26),min(960,x+315),min(540,y+90))).save(output/name)
                changed.append(dict(frame=obs.frame,photo=key,point=point,
                                    inventory=baseline.cave.hud_balances,crop=name))
        return answer

    def robot(view,point):
        counts["robot_inspections"]+=1
        counts["full_at_robot"]+=int(candidate.cave_printed_generator(view,point))
        return roles(view,point)

    with patch.object(original,"cave_tooltip",label),patch.object(original,"cave_role",robot):
        for n,(obs,control) in enumerate(pictures(recording),1):
            move=baseline.step(obs,[])
            assert (move.tool,move.params)==control, (recording.name,obs.frame)
    assert n==summary["steps"]==2999
    assert counts["paid_power"]+counts["paid_smelter"]==len(paid)
    return dict(reproduced_controls=n, counts=dict(counts),new_full_lines=changed)


def load_candidate(folder):
    script=(folder/"agent.py").read_text()
    book=json.loads((folder/"sdcp-contest.ipynb").read_bytes())
    assert any("".join(c["source"])=="%%writefile agent.py\n"+script for c in book["cells"])
    spec=util.spec_from_file_location("generator_history_participant",folder/"agent.py")
    module=util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module


if __name__=="__main__":
    source,kit,package,august,november,output=map(Path,sys.argv[1:])
    sys.path[:0]=[str(source),str(kit)]
    output.mkdir(exist_ok=True,parents=True)
    original=installed(source,"scheduled_generator_parent")
    candidate=load_candidate(package)
    result={p.name:replay(original,candidate,p,output) for p in (august,november)}
    print(json.dumps(result,indent=2))
