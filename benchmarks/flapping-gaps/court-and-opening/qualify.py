"""Summarize the frozen 30-second matches and check the supporting receipts."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
read=lambda name:json.loads((HERE/name).read_bytes())

def qualify():
    runs=read("results.json")
    freeze=read("package.json")
    parent=read("../../numbered-tiles/unchanged-picture/package.json")
    roles=read("final-roles.json")
    assert set(runs)==set(roles)
    courses=sorted(name[:-6] for name in runs if name.endswith("-after"))
    assert len(courses)==9
    summary={}
    for case in courses:
        before,after=(runs[case+"-"+r] for r in ("before","after"))
        assert [before["book"],after["book"]]==[parent["notebook"],freeze["notebook"]]
        assert before["seed"]==after["seed"]
        for row in (before,after):
            assert row["steps"]==149 and row["camera_frames"]==596 and not any(row["failures"].values())
            assert row["unreadable"]==0 and row["changes"] and row["changes"][0]["score"]==0
            assert row["peak"]==max(delta["score"] for delta in row["changes"])
        summary[case]={"previous":before["peak"],"trial":after["peak"],"met_three":after["peak"]>=3}
    hosted=read("kaggle/hosted.json")
    assert hosted["release_notebook"]==freeze["notebook"] and hosted["status"]=="COMPLETE" and hosted["is_private"]
    assert hosted["source_cells"]==28 and sorted(hosted["compiled_helpers_in_output"])==sorted(freeze["native_helpers"])
    stock=read("kaggle/starters.json")
    assert stock["downloaded"]==hosted["returned_sha256"] and len(stock["games"])==4
    assert all(v["matching_pictures"]==v["matching_controls"]==149 for v in stock["games"].values())
    return {"target":3,"matched_courses":len(courses),"passed":sum(v["met_three"] for v in summary.values()),
            "starter_matches":sum(v["matching_pictures"] for v in stock["games"].values()),"courses":summary}
if __name__=="__main__":
    print(json.dumps(qualify(),indent=2))
