"""On the first changed camera, restore the longer planning horizon and check the reply."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent


def replay(game,source,kit,comparison):
    sys.path[:0]=[str(source),str(kit),str(HERE.parent/"visible-cap")]
    import agent
    from race_packets import CATALOG,restore
    pin=json.loads((HERE/"builds.json").read_bytes())["trial"]["agent"]
    if sha256((source/"agent.py").read_bytes()).hexdigest()!=pin:
        raise ValueError("A different driver was supplied")
    target=comparison["first_different_request"]
    if target is None:return {"first_different_request":None}
    player=agent.Agent()
    tools=None
    def jpeg(key):
        raw=(game/"pictures"/(key+".jpg")).read_bytes()
        if sha256(raw).hexdigest()!=key:raise ValueError("Changed camera file")
        return raw
    def action(driver,packet):
        reply=driver.step(SimpleNamespace(**packet),tools)
        return [reply.tool,reply.params]
    with (game/"packets.jsonl").open() as frames,(game/"turns.jsonl").open() as log:
        for image,line in zip(frames,log,strict=True):
            record,turn=json.loads(image),json.loads(line)
            tools=record.get(CATALOG,tools)
            packet=restore(record,tools,jpeg)
            assert packet["frame"]==turn["frame"] and record["image"]==turn["image_sha256"]
            if turn["frame"]==target:
                other=deepcopy(player)
                actual=action(player,packet)
                unlimited=action(other,{**packet,"info":{**packet["info"],"remaining_s":None}})
                assert actual==[turn["tool"],turn["params"]]==comparison["contrast"]["trial"]["reply"]
                baseline=comparison["contrast"]["release"]
                return dict(first_different_request=target,picture=record["image"],same_picture=baseline["picture"]==record["image"],
                            remaining_s=packet["info"]["remaining_s"],fps=packet["info"]["fps"],grid_frames=packet["info"]["grid_frames"],
                            trial_horizon=agent.racing_horizon(packet["info"]),release_horizon=agent.TRACK_PLAN_TICKS,
                            trial_reply=actual,unlimited_reply=unlimited,original_release=baseline["reply"],
                            restored_release_reply=unlimited==baseline["reply"])
            if action(player,packet)!=[turn["tool"],turn["params"]]:
                raise ValueError("A decision before the divergence did not replay")
    raise ValueError("Registration's first changed frame is absent")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("game","source","kit","comparison","output"):cli.add_argument(name,type=Path)
    a=cli.parse_args()
    result=replay(a.game,a.source,a.kit,json.loads(a.comparison.read_bytes()))
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print(result)
