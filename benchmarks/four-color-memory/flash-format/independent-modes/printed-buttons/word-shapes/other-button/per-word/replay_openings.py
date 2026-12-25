"""Send the original first request to a fresh instance of each contest notebook."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
BENCH=next(p for p in HERE.parents if p.name=="benchmarks")
sys.path.insert(0,str(BENCH/"unfamiliar-paddle"))
from camera_replay import camera_turns, participant


def compare(root,mac,ubuntu,previous,trial,kit,output):
    sys.path[:0]=[str(trial/"installed"),str(kit)]
    from kaggle_evaluation.gga_gateway import _parse_action
    root.mkdir()
    results={}
    for host,camera in (("Mac",mac),("Ubuntu",ubuntu)):
        rows={}
        for role,pack in (("previous",previous),("trial",trial)):
            book=pack/"sdcp-contest.ipynb"
            with participant(pack/"installed",kit,book,root/(host+"-"+role)) as (client,identity):
                stream=camera_turns(camera,149,client.serialize_request)
                try:
                    turn,context,obs,tools,request=next(stream)
                    assert turn["frame"]==4
                    reply=client.send("predict",request)
                    assert not (reply.get("meta") or {}).get("error")
                    tool,params=_parse_action(reply)
                    rows[role]=dict(notebook=identity,request=context["wire_sha256"],bytes=context["wire_bytes"],
                                    jpeg=turn["image_sha256"],tool=tool,params=params)
                finally:
                    stream.close()
        assert len({row["request"] for row in rows.values()})==1
        results[host]=rows
    output.write_text(json.dumps(results,indent=2)+"\n")
    return results


if __name__=="__main__":
    print(compare(*(Path(s).resolve() for s in sys.argv[1:])))
