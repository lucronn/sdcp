"""Compare all between-turn camera images and accepted game-grid receipts from a fresh race archive."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile

def compare(path):
    cameras=[];receipts=[];commands=[]
    with tarfile.open(path) as archive:
        for role in ("release","trial"):
            folder="separate-road-"+role+"/"
            packets=[json.loads(line) for line in archive.extractfile(folder+"packets.jsonl")]
            turns=[json.loads(line) for line in archive.extractfile(folder+"turns.jsonl")]
            frames={};acks=[];moves=[]
            for pkt,turn in zip(packets,turns,strict=True):
                assert pkt["frame"]==turn["frame"] and pkt["image"]==turn["image_sha256"]
                for t,key in (*pkt.get("history",[]),*pkt["frames"]):
                    tick=round(t*pkt["info"]["fps"])
                    assert frames.setdefault(tick,key)==key
                rec=turn.get("previous")
                if rec:
                    acks.append([turn["frame"],rec["ok"],rec.get("frame"),rec.get("run_frame"),rec.get("error")])
                moves.append([turn["frame"],turn["tool"],turn["params"]])
            assert sorted(frames)==list(range(1,turns[-1]["frame"]+1))
            cameras.append(frames);receipts.append(acks);commands.append(moves)
    keys=sorted(set(cameras[0])|set(cameras[1]))
    differing=[k for k in keys if cameras[0].get(k)!=cameras[1].get(k)]
    return dict(camera_frames=len(keys),matching_pictures=len(keys)-len(differing),first_different_picture=next(iter(differing),None),
                requested_moves=[len(x) for x in commands],same_moves=commands[0]==commands[1],
                subsequent_receipts=[len(x) for x in receipts],same_receipts=receipts[0]==receipts[1],
                camera_digests=[sha256(json.dumps(c,sort_keys=True,separators=(",",":")).encode()).hexdigest() for c in cameras])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();r=compare(a.archive);a.output.write_text(json.dumps(r,indent=2)+"\n");print(r)
