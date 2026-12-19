"""Connect the two peak pictures to the spacing between the same issued keypresses."""
from collections import Counter
import json
from pathlib import Path
import sys

from live import game, OFFSETS, validate_window
from dated import check

HERE=Path(__file__).resolve().parent


def staircase(by_frame, initial, second):
    first_key,second_key=initial["params"].get("key"),second["params"].get("key")
    tiles=initial.get("maze_tiles") or ""
    if first_key not in OFFSETS or second_key not in OFFSETS or tiles.count("@")!=1 or tiles.count(">")!=1:
        return None
    middle=tiles.index("@")+OFFSETS[first_key]
    if middle+OFFSETS[second_key]!=tiles.index(">"):
        return None
    window=[]
    for f in range(initial["frame"],initial["frame"]+25,4):
        if f not in by_frame or not by_frame[f].get("maze_tiles"):break
        row=by_frame[f]
        window.append(dict(row,raw=row["maze_tiles"],corrections=[]))
    crossing=validate_window(window,first_key,second_key,middle,tiles.index(">"))
    if crossing and crossing["stair_arrow"]==second["frame"]:
        return crossing
    return None


def report(day):
    pair=check(day,HERE/"full")
    series={}
    by_frame={}
    peaks={}
    for role in ("selected","candidate"):
        pack=game(HERE/"full"/(day+"-"+role))
        ref=pair["participants"][role]["peak"]
        peaks[role]=ref
        by_frame[role]={r["frame"]:r for r in pack["turns"]}
        series[role]=[r for r in pack["turns"] if r["frame"]<=ref["peak_frame"] and r["tool"]!="skip"]
    old,new=series.values()
    assert len(old)==len(new)>1 and all(a["tool"]==b["tool"]=="press_key" and a["params"]==b["params"]
                                         for a,b in zip(old,new))
    assert peaks["selected"]["peak_picture"]==peaks["candidate"]["peak_picture"]
    assert old[0]["frame"]==new[0]["frame"]
    shifts=[]
    last_shift=0
    for i,(a,b) in enumerate(zip(old,new)):
        shift=a["frame"]-b["frame"]
        change=shift-last_shift
        last_shift=shift
        if not change:continue
        one=staircase(by_frame["selected"],old[i-1],a)
        two=staircase(by_frame["candidate"],new[i-1],b)
        same_start=all(old[i-1].get(k)==new[i-1].get(k) for k in ("maze_tiles","hud"))
        same_arrival=bool(one and two and all(by_frame["selected"][one["arrival"]][k]==by_frame["candidate"][two["arrival"]][k] for k in ("maze_tiles","hud")))
        stair_change=bool(same_start and same_arrival and one["duration_frames"]-two["duration_frames"]==change)
        shifts.append(dict(key_number=i+1,key=a["params"]["key"],selected_frame=a["frame"],candidate_frame=b["frame"],
                           added_lead_frames=change,verified_stair_ledger=stair_change,
                           selected_crossing=one if stair_change else None,candidate_crossing=two if stair_change else None))
    first,second=peaks.values()
    peak_lead=first["peak_frame"]-second["peak_frame"]
    assert peak_lead==sum(r["added_lead_frames"] for r in shifts)==last_shift
    counts=Counter(r["added_lead_frames"] for r in shifts)
    stairs=[r for r in shifts if r["verified_stair_ledger"]]
    return dict(date=pair["date"],identical_keys=len(old),arrows=sum(r["params"]["key"] in OFFSETS for r in old),
                peak=first["peak"],identical_peak_jpeg=first["peak_picture"],
                selected_peak_s=first["peak_frame"]/20,candidate_peak_s=second["peak_frame"]/20,total_lead_s=peak_lead/20,
                changed_spacing=len(shifts),changes_by_frames=dict(counts),stair_windows=len(stairs),
                observed_lead_from_matched_stairs_s=sum(r["added_lead_frames"] for r in stairs)/20,changes=shifts)


if __name__=="__main__":
    print(json.dumps(report(sys.argv[1]),indent=2))
