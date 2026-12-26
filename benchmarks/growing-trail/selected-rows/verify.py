"""Check the published colors against original pictures, and recompute the timing and live results."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
import tarfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from camera import BOARDS, HERE, digest, read
from practice import PINS, SALT, score
sys.path.append(str(HERE.parent))
from measure_trail import contents


def expand(path,target):
    with tarfile.open(path) as tar:
        tar.extractall(target,filter="data")


def ledger(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def full_reference(board,root):
    archive=HERE.parent/"vacated"/f"trial-{board}.tar.xz"
    record=read(root/"full-reader.json")[board]
    assert digest(archive)==record["archive"]
    files=contents(archive)
    pictures={round(t*20):key for p in json.loads(files["pictures.json"]) for t,key in p["recent"]}
    expected_actions=[[r["frame"],[r["tool"],r["params"]]] for r in map(json.loads,files["turns.jsonl"].splitlines())]
    assert sha256(json.dumps(expected_actions,sort_keys=True).encode()).hexdigest()==record["actions"]
    assert len(expected_actions)==record["turns"]==2999 and record["different"]==0
    path=root/f"{board}-full-colors.json.gz"
    assert digest(path)==record["ledger_sha256"]
    reference={}
    for tick,key,ident,expected in ledger(path):
        assert pictures[tick]==key and key==sha256(files["pictures/"+key+".jpg"]).hexdigest()
        m=record["maps"][ident]
        assert sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()==ident
        with Image.open(BytesIO(files["pictures/"+key+".jpg"])) as im:
            assert im.size==(m["width"],m["height"])
            rgb=np.asarray(im.convert("RGB"))
        value=rgb[m["border_y"],m["border_x"]].tobytes()+rgb[np.array(m["ys"])[:,None],m["xs"]].tobytes()
        assert sha256(value).hexdigest()==expected and tick not in reference
        reference[tick]=(key,expected,len(value)//3)
    assert len(reference)==record["reads"]==3000
    return record,reference,[r[0] for r in expected_actions]


def timing(folder,pub,board,full,reference,frames):
    report=read(folder/"results.json")
    assert report==pub
    r=report["boards"][board]
    audit=read(folder/f"{board}-pixels.json")
    assert r["pixels"]==audit and audit["actions"]==full["actions"] and audit["different"]==0
    colors=folder/f"{board}-pixels.json.gz"
    assert digest(colors)==audit["frames_sha256"]
    raw=ledger(colors)
    assert len({v[0] for v in raw})==len(raw)
    points=0
    for tick,sha,sampled,complete in raw:
        key,expected,count=reference[tick]
        assert sha==key and sampled==complete==expected
        points+=count
    c=audit["counts"]
    assert len(raw)==c["partial_reads"] and c["compared_points"]==points and c["different_pixels"]==0
    assert audit["partial_rgb"]==audit["expected_rgb"]
    assert c["partial_reads"]+c["full_picture_reads"]==c["changed_picture_calls"]==full["reads"]
    assert c["partial_rgb_bytes"]==sum(p["width"]*p["packed_rows"]*3*p["reads"] for p in audit["plans"])
    assert c["equivalent_full_rgb_bytes"]==sum(p["width"]*p["height"]*3*p["reads"] for p in audit["plans"])
    for index,pair in enumerate(r["samples"],start=1):
        for role,row in pair.items():
            assert row==read(folder/f"{board}-{index}-{role}.json") and row["actions"]==full["actions"]
            assert row["turns"]==len(frames) and row["different"]==0 and row["archive"]==full["archive"]
            assert row["notebook"]==read(PINS[role])["notebook"]
            path=folder/row["raw"]
            assert digest(path)==row["raw_sha256"]
            sample=ledger(path)
            assert sample["frames"]==frames and len(sample["ns"])==len(frames) and min(sample["ns"])>0
            assert sum(sample["ns"])==row["cpu_ns"]
    med={role:median(pair[role]["cpu_ns"] for pair in r["samples"]) for role in PINS}
    assert len(r["samples"])==3 and r["median_cpu_ns"]==med
    pct=100*(1-med["candidate"]/med["previous"])
    coverage=c["partial_reads"]/c["changed_picture_calls"]
    assert r["complete_cpu_reduction_pct"]==pct and r["coverage"]==coverage and r["exact"]
    assert r["passed"]==(coverage>=.90 and pct>=20)


def verify(assets):
    for name,row in read(HERE/"archives.json").items():
        p=assets/name
        assert digest(p)==row["sha256"] and p.stat().st_size==row["bytes"],name
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        expand(assets/"previous-full-colors.tar.gz",root/"reference")
        for host in ("mac","ubuntu"):
            expand(assets/f"{host}-camera.tar.gz",root/host)
            bounds=read(root/host/"boundaries.json")
            assert bounds==read(HERE/f"{host}-boundaries.json") and len(bounds)==9
            assert all(s["matched_reference"] for s in bounds.values())
            assert bounds["shift at same dimensions"]["full_reads"]==bounds["different dimensions"]["full_reads"]==1
            assert bounds["two pictured food cells"]["cells"]==0
        for board in BOARDS:
            full,refs,frames=full_reference(board,root/"reference")
            for host in ("mac","ubuntu"):
                timing(root/host,read(HERE/f"{host}.json"),board,full,refs,frames)
        expand(assets/"fresh-games.tar",root/"fresh")
        score(root/"fresh",root/"live.json",pins=PINS,salt=SALT)
        assert read(root/"live.json")==read(HERE/"fresh.json")
        stock=read(HERE/"stock.json")
        assert stock["notebook"]==read(PINS["candidate"])["notebook"]
        with tarfile.open(assets/"stock-replays.tar.gz") as tar:
            for name,s in stock["games"].items():
                rows=[json.loads(line) for line in gzip.decompress(tar.extractfile(name+".jsonl.gz").read()).splitlines()]
                assert len(rows)==s["matches_live"]==s["matches_fresh"]==149
                assert all(actual==expected and len(wire)==64 for _,wire,expected,actual in rows)
    print("Verified the original RGB coordinates and colors, full controls, CPU samples, live outcomes and release bytes.")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("assets",type=Path)
    verify(p.parse_args().assets)
