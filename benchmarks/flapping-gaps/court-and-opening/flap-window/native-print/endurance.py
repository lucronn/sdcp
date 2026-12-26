"""Verify and score the final notebook on the same recorded 90-second independent course."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from compare import HERE, actions, camera


def check(root, kit, studies=(HERE.parent,HERE)):
    sys.path[:0] = [str(kit), str(HERE.parents[3] / "unfamiliar-paddle"), str(HERE.parents[1])]
    from camera_replay import camera_turns
    from independent_score import ink, read_score
    from kaggle_evaluation.core.relay import Client
    serialize = Client("127.0.0.1").serialize_request
    refs = {}
    for value, (tick,key) in json.loads((HERE.parent/"endurance-anchors.json").read_bytes()).items():
        original = root/"endurance-calibration"
        raw=(original/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(raw).hexdigest()==camera(original)[tick]==key
        refs[int(value)]=ink(raw)
    results={}
    folders=[root/"endurance-previous",root/"endurance-new"]
    for name,folder,study in zip(("previous","trial"),folders,studies,strict=True):
        meta=json.loads((folder/"practice.json").read_bytes())
        assert meta["practice_date"]=="2031-05-08" and meta["practice_seed_salt"]=="flight-duration-v1"
        assert meta["notebook_sha256"]==json.loads((study/"package.json").read_bytes())["notebook"]
        assert meta["steps"]==449 and not any(meta[k] for k in ("agent_errors","refused","dropped"))
        turns=[t for t,*_ in camera_turns(folder,meta["steps"],serialize)]
        assert [t["frame"] for t in turns]==list(range(4,1800,4)) and all(t["previous"]["ok"] for t in turns[1:])
        row=read_score(folder,refs)
        assert row["camera_frames"]==1796 and not row["unreadable"]
        prev=0
        for event in row["changes"]:
            assert event["score"] in (0,prev+1)
            prev=event["score"]
        results[name]={**row,"decisions":len(turns),"seed":meta["seed"],"notebook":meta["notebook_sha256"]}
    assert results["previous"]["seed"]==results["trial"]["seed"]
    for key,source in (("matching_pictures",camera),("matching_controls",actions)):
        old,new=map(source,folders)
        assert set(old)==set(new)
        results[key]=sum(old[t]==new[t] for t in old)
    return results


if __name__=="__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
