"""Reconcile the frozen trial conditions with the native cameras and Kaggle download."""
from pathlib import Path
import json
from native import HERE,load


def qualify():
    package=load(HERE/"package.json")
    if load(HERE/"ubuntu-environment.json")["package"]!=package:
        raise ValueError("The native packages differ")
    mac=load(HERE/"mac-results.json");ubuntu=load(HERE/"ubuntu-results.json")
    outcomes={}
    for platform,data,names in (("mac",mac,{"april30","may9","may21"}),
                                ("ubuntu",ubuntu,{"may21","june7","june18"})):
        if set(data)!=names:
            raise ValueError(f"Missing {platform} course")
        for value in data.values():
            for r in (value["parent"],value["revised"]):
                if not r["complete"] or r["wire_decisions"]!=149 or r["camera_frames"]!=596 or any(r["failures"].values()):
                    raise ValueError("Incomplete live organizer evidence")
            if value["revised"]["notebook"]!=package["notebook"] or value["revised"]["gates_in_one_life"]<3:
                raise ValueError("Unmet three-gate criterion")
        outcomes[platform]={n:[r["parent"]["gates_in_one_life"],r["revised"]["gates_in_one_life"]]
                            for n,r in data.items()}
    old=load(HERE/"regressions.json");disputed=load(HERE/"replays.json");continuity=load(HERE/"continuity.json")
    if (len(old["flight"])!=14 or any(r["status"]!="matched" for r in old["flight"].values())
            or sum(r["matching_controls"] for r in old["flight"].values())!=2386
            or len(old["mixed"]["games"])!=8 or sum(r["matching_actions"] for r in old["mixed"]["games"].values())!=1192
            or len(disputed)!=6 or any(r["matching"]!=r["requests"] or r["matching"]!=149 for r in disputed.values())
            or len(continuity)!=3 or any(r["matching_decisions"]!=149 or r["matching_pictures"]!=596 for r in continuity.values())):
        raise ValueError("Prior camera continuity failed")
    receipts=load(HERE/"kaggle/starters.json");host=load(HERE/"kaggle/hosted.json")
    if (host["status"]!="COMPLETE" or not host["is_private"] or host["enable_internet"]
            or host["release_notebook"]!=package["notebook"] or host["returned_sha256"]!=receipts["downloaded"]
            or host["compiled_helpers_in_output"]!=package["native_helpers"] or len(receipts["games"])!=4
            or any(not v["qualifies"] or v["matching_pictures"]!=149 or v["matching_controls"]!=149
                   or v["receipts_due"]!=148 for v in receipts["games"].values())):
        raise ValueError("The returned participant did not qualify")
    if any(not load(HERE/f"camera-storage-{platform}.json")["restored"] for platform in ("mac","ubuntu")):
        raise ValueError("The released camera archive was not recounted")
    return {"qualified":True,"notebook":package["notebook"],"parent_and_revision_gates":outcomes,
            "live_decisions":1788,"live_pictures":7152,"installed_tests_mac_and_ubuntu":package["installed_tests"],
            "earlier_flight_controls":2386,"other_game_controls":1192,"disputed_course_replay_controls":894,
            "downloaded_starter_pictures_and_controls":596,"ranked_submission":False}


if __name__=="__main__":
    print(json.dumps(qualify(),indent=2))
