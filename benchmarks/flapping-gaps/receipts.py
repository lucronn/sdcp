"""Recount runs, verify organizer wire packets, and archive the original evidence."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

import numpy as np
from PIL import Image

from score import measure, mask_shape

HERE=Path(__file__).resolve().parent
ROLES={"original-before":"baseline","original-prototype":"dev-1","simple-controller":"dev-2",
       "development-before":"dev-repaired-before","development-after":"dev-3","viewport-before":"hold-repaired-before",
       "viewport-after":"hold-after","transfer-before":"transfer-before","transfer-after":"transfer-after"}


def zero_outline(raw):
    with Image.open(BytesIO(raw)) as im:
        w,h=im.size
        arr=np.asarray(im.crop((round(.47*w),round(.055*h),round(.55*w),round(.185*h))).convert("RGB"))
    return mask_shape(arr.max(axis=2)<65)


def transfer_zero(folder,reference):
    turns=map(json.loads,(folder/"turns.jsonl").read_text().splitlines())
    if any(t["tool"]!="skip" for t in turns):
        raise ValueError("Opening-only referee cannot score a played game")
    packets=json.loads((folder/"pictures.json").read_bytes())
    frames={round(t*20):key for p in packets for t,key in p["recent"]}
    keys=set(frames.values())
    for key in keys:
        raw=(folder/"pictures"/(key+".jpg")).read_bytes()
        if sha256(raw).hexdigest()!=key or (zero_outline(raw)!=reference).mean()>.08:
            raise ValueError("The pictured counter no longer matches the inspected opening zero")
    return {"peak":0,"camera_frames":len(frames),"unreadable":0,
            "opening_zero_jpeg":packets[0]["recent"][0][1]}


def receipts(root,kit):
    sys.path[:0]=[str(kit),str(HERE.parent/"unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    from camera_replay import camera_turns

    # The same serializer used by the organizer builds and checks every request.
    client=Client("127.0.0.1")
    transfer=root/"transfer-before"
    first=json.loads((transfer/"pictures.json").read_bytes())[0]["recent"][0][1]
    zero=zero_outline((transfer/"pictures"/(first+".jpg")).read_bytes())
    records={}
    for role,name in ROLES.items():
        folder=root/name
        summary=json.loads((folder/"practice.json").read_bytes())
        book=json.loads((folder/"notebook/listening.json").read_bytes())["notebook_sha256"]
        turns=[t for t,*_ in camera_turns(folder,summary["steps"],client.serialize_request)]
        record=transfer_zero(folder,zero) if role.startswith("transfer-") else measure(folder)
        record.update(notebook=book,seed=summary["seed"],steps=len(turns),
                      input_counts=dict(Counter(t["tool"] for t in turns)),
                      failures={k:summary[k] for k in ("agent_errors","refused","dropped")})
        records[role]=record
    return records


def archive(root,paths,target):
    with tarfile.open(target,"w:gz",compresslevel=3) as tar:
        for role,name in paths.items():
            folder=root/name
            for item in ("pictures","pictures.json","camera-requests.jsonl","turns.jsonl","practice.json","submission.parquet"):
                tar.add(folder/item,arcname=role+"/"+item)


if __name__=="__main__":
    from argparse import ArgumentParser
    cli=ArgumentParser(description=__doc__)
    for name in ("root","kit","output"):cli.add_argument(name,type=Path)
    args=cli.parse_args()
    result=receipts(args.root,args.kit)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    archive(args.root,ROLES,args.root/"flight-cameras.tar.gz")
