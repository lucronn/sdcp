"""Read the camera checks, ordinary public-game circuits and private notebook save."""
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def decision(results):
    cases = {case:read(results/("mac-"+case+".json")) for case in ("correct","exchanged","handoff","late")}
    linux = read(results/"ubuntu-handoff.json")
    hosts = {host:read(results/("stock-"+host+".json")) for host in ("mac","ubuntu")}
    kaggle = read(results/"kaggle-check.json")
    repeat = read(results/"repeat.json")
    tests = {"mac_courts": all(r["passed"] for r in cases.values()), "ubuntu_handoff": linux["passed"],
             "public_circuits": all(r["passed"] and r["kit_files"]==102 for r in hosts.values()),
             "ubuntu_save_layouts": hosts["ubuntu"]["save_layouts"]==["flat","nested"],
             "returned_notebook":sum(kaggle["replayed_controls"].values())==897,
             "fresh_repeat": repeat["matching_moves"]==299 and repeat["matching_pictures"]==1196}
    return {"eligible":all(tests.values()),"checks":tests,
            "matching_standard_moves":{host:sum(g["matching_controls"] for g in v["games"].values())
                                       for host,v in hosts.items()},
            "matching_returned_controls":sum(kaggle["replayed_controls"].values()),
            "repeat":repeat}


if __name__=="__main__":
    folder,output=map(Path,sys.argv[1:])
    result=decision(folder)
    output.write_text(json.dumps(result,indent=2)+"\n")
    print(result)
