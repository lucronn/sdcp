"""Reproduce the first different move and check the actual photographs around the pickup."""
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from unittest.mock import patch

from race import BASE,BENCH,HERE


def inspect(camera, old_book, book, installed, kit, recorder, output):
    sys.path[:0]=[str(installed),str(kit)]
    import agent
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client
    from PIL import ImageChops

    driver=run_path(str(BENCH/"unfamiliar-paddle/camera_replay.py"))
    expected={k:json.loads((p/"package.json").read_bytes())["notebook"] for k,p in (("old",BASE),("new",HERE))}
    assert {k:sha256(b.read_bytes()).hexdigest() for k,b in (("old",old_book),("new",book))}==expected
    output.mkdir()
    reports={}
    for role,notebook in (("old",old_book),("new",book)):
        dest=output/role
        subprocess.run([sys.executable,"-B",BENCH/"unfamiliar-paddle/camera_replay.py",camera,notebook,dest,
                        "--official",kit,"--practice-source",recorder],check=True,stdout=sys.stderr)
        reports[role]=json.loads((dest/"comparison.json").read_bytes())
    first=reports["new"]["first_difference"]
    assert reports["old"]["status"]=="matched" and reports["old"]["matching_controls"]==149
    assert first["frame"]==356 and first["recorded"]!=first["replay"]
    state=agent.Agent()
    reader=agent.committed_refill_mask
    changes=[]
    def measured(mask,previous,player,obs,speed):
        result=reader(mask,previous,player,obs,speed)
        if result is not mask:
            area=ImageChops.difference(result,mask).getbbox()
            prior=(area[0],area[1]-round(speed*obs.info["grid_frames"]),area[2],area[3]-round(speed*obs.info["grid_frames"]))
            changes.append({"frame":obs.frame,"box":area,"previous_box":prior,"car":player,"speed":speed,
                            "other_visible_blue_pixels":result.histogram()[255]})
        return result

    steps=json.loads((camera/"practice.json").read_bytes())["steps"]
    serialize=partial(Client.serialize_request,None)
    for row,ctx,raw,tools,_ in driver["camera_turns"](camera,steps,serialize):
        obs=Observation(**raw)
        if row["frame"]==first["frame"]:
            other=deepcopy(state)
            with patch.object(agent,"committed_refill_mask",side_effect=lambda mask,*args:mask):
                restored=other.step(obs,tools)
        with patch.object(agent,"committed_refill_mask",side_effect=measured):
            reply=state.step(obs,tools)
        if row["frame"]==first["frame"]:
            assert [reply.tool,reply.params]==first["replay"] and [restored.tool,restored.params]==first["recorded"]
            assert ctx["wire_sha256"]==first["request"]
            program=obs.program
            break
        assert [reply.tool,reply.params]==[row["tool"],row["params"]]
    assert len(changes)==1 and changes[0]["frame"]==first["frame"]
    pictures=driver["verified_pictures"](camera,20,serialize)
    observed=[]
    for tick in range(356,361):
        jpeg=pictures[tick]["jpeg"]
        road=agent.track_image((camera/"pictures"/(jpeg+".jpg")).read_bytes())
        colors=agent.race_colors(road)
        observed.append({"frame":tick,"jpeg":jpeg,"car":agent.track_player(colors.car,colors.filled)})
    assert observed[2]["car"][2]>observed[0]["car"][2]+.2
    return {"original":{"decisions":reports["old"]["matching_controls"],"book":expected["old"]},
            "trial":{"same_before":reports["new"]["matching_controls"],"book":expected["new"]},
            "first_difference":first,"restored_release_action":[restored.tool,restored.params],"confirmed_square":changes[0],
            "committed_program":program,"photographed_cars":observed}


if __name__=="__main__":
    print(json.dumps(inspect(*(Path(x).resolve() for x in sys.argv[1:])),indent=2))
