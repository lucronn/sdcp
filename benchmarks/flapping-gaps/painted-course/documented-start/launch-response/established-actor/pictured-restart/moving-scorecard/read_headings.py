"""Read the two original July camera streams without sending any input."""
from pathlib import Path
import json
import sys
from time import process_time_ns
import numpy as np

HERE = Path(__file__).resolve().parent


def check(cameras, source):
    sys.path.insert(0,str(source))
    from agent import component_boxes, game_thumbnail, shared_game_label_reader
    from flap_flight import flight_end_heading
    first = json.loads((HERE.parent/"ending.json").read_bytes())
    totals = {}
    for name,expected in first.items():
        folder=cameras/(name+"-revised")
        photos=json.loads((folder/"pictures.json").read_bytes())
        seen=[]
        missed=[]
        early=[]
        cpu=[]
        for packet in photos:
            raw=(folder/"pictures"/(packet["image"]+".jpg")).read_bytes()
            t=process_time_ns()
            found=flight_end_heading(game_thumbnail(raw,480),component_boxes)
            cpu.append((process_time_ns()-t)/1e6)
            frame=packet["frame"]
            if found is not None:
                seen.append(frame)
                if frame<expected["first_frame"]:
                    early.append(frame)
            elif frame>=expected["first_frame"]:
                missed.append(frame)
        old=[]
        for packet in (photos[0],photos[-1]):
            raw=(folder/"pictures"/(packet["image"]+".jpg")).read_bytes()
            for width in (480, json.loads((folder/"pictures.json").read_bytes())[0]["info"]["width"]):
                previous=shared_game_label_reader()(game_thumbnail(raw,width),"game over")
                old.append(dict(frame=packet["frame"],width=width,box=previous))
        totals[name]=dict(decisions=len(photos),confirmed_heading_decisions=expected["decisions_during_heading"],
            first_read=seen[0] if seen else None,positive_reads=len(seen),reads_before_confirmed_heading=early,
            missed_during_confirmed_heading=missed,original_reader_samples=old,
            median_cpu_ms=float(np.median(cpu)),p95_cpu_ms=float(np.quantile(cpu,.95)),max_cpu_ms=max(cpu))
    return totals


if __name__=="__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
