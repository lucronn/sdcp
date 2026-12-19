"""Join every timed replay to the recorded picture, action and next acknowledgement."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

from replay import HERE, load_tape


def report(path):
    timing=json.loads(gzip.decompress(path.read_bytes()))
    games, images=load_tape()
    foundation=json.loads((HERE/"foundation.json").read_bytes())
    assert games["opening-check"]["turns"][-1]["image_sha256"]==foundation["stress_picture"]
    assert timing["host"] in ("mac","linux") and len(timing["pairs"])>=5
    summary={}
    for name,game in games.items():
        turns=game["turns"]
        assert [r["frame"] for r in turns]==list(range(4,4*len(turns)+1,4))
        assert all(r["image_sha256"] in images for r in turns)
        first=next((r["frame"] for r in turns if r["params"].get("key") in ("ArrowDown","ArrowUp","ArrowLeft","ArrowRight")),None)
        if name!="opening-check":
            assert first==64 and turns[-1]["frame"]==first+32
        for previous,current in zip(turns,turns[1:]):
            ack=current["previous"]
            assert ack["tool"]==previous["tool"] and ack["ok"] is True and ack["frame"]==current["frame"]
            assert previous["frame"] <= ack["run_frame"] <= ack["received_frame"] <= current["frame"]
            assert not any(ack.get(k) for k in ("error","dropped","notice","replaced"))
        metrics={"frame_12":lambda r:r["frame"]==12}
        if first is not None:
            metrics.update(through_first_arrow=lambda r:r["frame"]<=first,
                           first_arrow=lambda r:r["frame"]==first,through_eight_later=lambda r:True)
        times={k:{} for k in metrics}
        for role in ("parent","candidate"):
            samples=[]
            for pair in timing["pairs"]:
                data=pair[role][name]
                assert len(data)==len(turns)
                for row,recorded in zip(data,turns):
                    assert all(row[k]==recorded[k] for k in ("frame","tool","params"))
                    assert row["cpu"]>0 and row["wall"]>0
                    if row["frame"]==4:
                        assert row["room_frame"] is None
                    else:
                        assert (row["room_frame"],row["cadence"])==(recorded["frame"],recorded["grid_frames"])
                    if role=="candidate" and row["frame"]<44:
                        assert not row["scene_measured"]
                samples.append(data)
            for key,wanted in metrics.items():
                times[key][role]=round(median(sum(r["cpu"] for r in rows if wanted(r)) for rows in samples)/1e6,3)
        for record in times.values():
            record["cpu_reduction_pct"]=round(100*(1-record["candidate"]/record["parent"]),2)
        passes = times["frame_12"]["cpu_reduction_pct"]>=30
        if first is not None:
            passes &= times["through_first_arrow"]["cpu_reduction_pct"]>=20 and times["first_arrow"]["cpu_reduction_pct"]>=-10
        summary[name]=dict(first_arrow=first,checked_turns=len(turns),distinct_pictures=len({r["image_sha256"] for r in turns}),
                           median_thread_cpu_ms=times,met_replay_thresholds=passes)
    return dict(host=timing["host"],pairs=len(timing["pairs"]),notebooks=json.loads((HERE/"identity.json").read_bytes()),
                results=summary,passed=all(row["met_replay_thresholds"] for row in summary.values()))


if __name__=="__main__":
    print(json.dumps(report(Path(sys.argv[1])),indent=2))
