"""Compare a one-second-ahead forecast with the ball simply staying at its pictured height."""
from functools import lru_cache
from statistics import median
from pathlib import Path
import json
import sys

from audit import observations, read


def measure(folder, score, forecasts):
    frames = {t:k for packet in read(folder/"pictures.json") for t,k in packet["recent"]}
    width,height = score["viewport"]
    @lru_cache(maxsize=100)
    def marks(k):
        return observations((folder/"pictures"/(k+".jpg")).read_bytes(),(width,height))
    rows = []
    for event in score["events"]:
        side, end = event["side"], event["t"]
        row = dict(side=side,outcome=event["kind"],event=end)
        rows.append(row)
        nearby = [(t,marks(k)[side][1]) for t,k in frames.items() if end-.45<=t<=end+.06]
        # The original paddle face is at x=730. A fifteen-pixel ball meets it with its
        # center at 722.5. Use the first photographed approach, before it can reverse.
        face = next(((t,p) for (prev,old),(t,p) in zip(nearby,nearby[1:])
                     if p and old and 0<t-prev<=.101 and old[0]<p[0]
                     and abs(p[0]-722.5)<=2.5),None)
        if not face:
            row["unavailable"]="unobserved contact plane"
            continue
        t,point=face
        choices=[f for f in forecasts if f.get("side")==side and 1-1e-7<=t-f["frame"]/20<=1.4000001]
        if not choices:
            row["unavailable"]="no forecast one to 1.4 seconds in advance"
            continue
        f=choices[-1]
        observed=point[1]+(height-600)//2
        target=f["vertical"]*height-.5
        current=f["ball_vertical"]*height-.5
        row.update(target_frame=f["frame"],lead_s=round(t-f["frame"]/20,2),
                   observed_frame=round(t*20),observed_y=observed,forecast_y=round(target,2),
                   prior_ball_y=round(current,2),error_px=round(abs(target-observed),2),
                   persistence_error_px=round(abs(current-observed),2))
    eligible=[r for r in rows if "error_px" in r]
    return dict(events=len(rows),eligible=len(eligible),
                median_error_px=median(r["error_px"] for r in eligible) if eligible else None,
                median_persistence_error_px=median(r["persistence_error_px"] for r in eligible) if eligible else None,
                rows=rows)


if __name__=="__main__":
    root,scores,forecasts,dest=map(Path,sys.argv[1:])
    result=measure(root,read(scores)["standard"]["trial"],read(forecasts))
    dest.write_text(json.dumps(result,indent=2)+"\n")
