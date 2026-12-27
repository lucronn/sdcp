"""Reconcile camera timing, input receipts, notebook digests and the organizer's output."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl

from stage import CASES

HERE = Path(__file__).resolve().parent


def audit(folder, case, role, *, package=None, conditions=None):
    expected = HERE if role == "trial" else HERE.parent/"ring-stacking/confirmed-moves"
    book = json.loads(((package or expected)/"package.json").read_bytes())["notebook"]
    size, day, salt = conditions or CASES[case][1:]
    p = json.loads((folder/"practice.json").read_bytes())
    cams = json.loads((folder/"pictures.json").read_bytes())
    official, = json.loads((folder/"gga_run_details.json").read_bytes())["per_game_results"]
    turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    requests = [json.loads(line) for line in (folder/"camera-requests.jsonl").read_bytes().splitlines()]
    assert (p["notebook_sha256"],p["practice_date"],p["practice_seed_salt"]) == (book,day,salt)
    assert (cams[0]["info"]["width"],cams[0]["info"]["height"]) == size
    assert official["seed"] == p["seed"] and p["game_s"] == official["elapsed_s"] == 30
    assert pl.read_parquet(folder/"submission.parquet").to_dicts() == [p["gateway_row"]]
    assert p["steps"] == len(turns) == len(cams) == len(requests)
    digests = set()
    receipts = []
    for i,(turn,cam,request) in enumerate(zip(turns,cams,requests,strict=True)):
        assert turn["frame"] == cam["frame"] == request["frame"] and turn["seconds"]==cam["seconds"]
        assert turn["image_sha256"] == cam["image"] and cam["image"] in {key for _,key in cam["recent"]}
        assert not {"game_id","title","genre"}.intersection(cam.get("info") or {})
        digests.update(key for _,key in cam["recent"])
        if i:
            previous = turn["previous"]
            receipts.append(previous)
            assert previous["tool"] == turns[i-1]["tool"]
            if previous["ok"]:
                assert not previous.get("error") and turns[i-1]["frame"] < previous["run_frame"] <= turn["frame"]
    for key in digests:
        assert sha256((folder/"pictures"/(key+".jpg")).read_bytes()).hexdigest() == key
    return {"case":case,"notebook":book,"seed":p["seed"],"seconds":p["game_s"],"decisions":len(turns),
            "receipts":len(receipts),"applied":sum(r["ok"] is True for r in receipts),"actions":dict(Counter(r["tool"] for r in turns)),
            "refused":p["refused"],"dropped":p["dropped"],"agent_errors":p["agent_errors"],
            "missed_ticks":p["decision_grid"]["unobserved_points"],"practice_output":p["gateway_row"],
            "unique_camera_images":len(digests),"last_frame":turns[-1]["frame"]}


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1]),sys.argv[2],sys.argv[3]),indent=2))
