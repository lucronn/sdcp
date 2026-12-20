"""Verify both ordinary games, their action receipts, score pictures and opening CPU."""
import argparse
import gzip
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

from PIL import Image
import polars as pl

HERE=Path(__file__).resolve().parent
BENCH=HERE.parent
sys.path.insert(0,str(BENCH/"maze-reserves/current-april"))
from verify import accepted, counters

spec=spec_from_file_location("title_comparison",BENCH/"maze-title-screen/check.py")
title=module_from_spec(spec)
spec.loader.exec_module(title)


def result(host, day, folder, *, identity=HERE/"identity.json"):
    date={"july":"2026-07-23","september":"2026-09-16"}[day]
    ids=json.loads(identity.read_bytes())
    bundles={}
    extra={}
    for role in ("parent","candidate"):
        name="-".join((host,day,role))
        raw=json.loads(gzip.decompress((folder/(name+".json.gz")).read_bytes()))
        p,rows=raw["practice"],raw["turns"]
        [game]=raw["details"]["per_game_results"]
        assert game["status"]=="ok" and game["game_id"]==p["game"]=="blarglike" and p["game_s"]==game["elapsed_s"]==30
        assert game["seed"]==p["seed"] and game["steps"]==len(rows)==p["steps"]
        assert all((not game[k]) for k in ("action_errors","dropped"))
        parquet=folder/(name+".parquet")
        assert sha256(parquet.read_bytes()).hexdigest()==raw["sources"]["submission.parquet"]
        assert pl.read_parquet(parquet).to_dicts()==[p["gateway_row"]]
        peak=p["displayed_peak"]
        peak_row=next(r for r in rows if r["frame"]==peak["frame"])
        digest=peak_row["image_sha256"]
        pic=folder/"pictures"/(digest+".jpg")
        assert sha256(pic.read_bytes()).hexdigest()==digest
        with Image.open(pic) as image:
            assert counters(image.convert("RGB"))=={k:peak[k] for k in ("battery","nutrients","floor","score")}
        arrow=next(r for r in rows if r["tool"]=="press_key" and r["params"].get("key","").startswith("Arrow"))
        bad=[r["frame"] for old,r in zip(rows,rows[1:]) if not accepted(r,old)]
        late=sorted(set(range(4,600,4)).difference(r["frame"] for r in rows))
        grid=p["decision_grid"]
        assert len(late)==grid["unobserved_points"]==sum(grid["missed_points"].values())
        extra[role]=dict(first_arrow=arrow["frame"],key=arrow["params"]["key"],peak_picture=digest,
                         missing=late,bad_acknowledgements=bad,through_first_arrow_cpu_ms=round(sum(
                             r["agent_cpu_ns"] for r in rows if r["frame"]<=arrow["frame"])/1e6,3))
        bundles[role]=raw
    compared=title.compare_game(bundles["parent"],bundles["candidate"],dict(ids,selected=ids["parent"],selected_agent=ids["parent_agent"]),date)
    for role,label in (("parent","selected"),("candidate","candidate")):
        assert sorted(extra[role]["missing"])==compared[label]["missing"]
    tape=json.loads(gzip.decompress((HERE/"openings.json.gz").read_bytes()))[day]["turns"]
    opening_agreement={}
    for role,bundle in bundles.items():
        by_frame={r["frame"]:r for r in bundle["turns"]}
        matched=sum(r["frame"] in by_frame and all(by_frame[r["frame"]][k]==r[k] for k in ("image_sha256","tool","params")) for r in tape)
        opening_agreement[role]={"matched_original_pictures_and_moves":matched, "total":len(tape)}
    return dict(host=host,date=date,extra=extra,comparison=compared,opening_replay=opening_agreement)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("host",choices=("mac","linux"));p.add_argument("day",choices=("july","september"))
    p.add_argument("folder",type=Path,nargs="?",default=HERE/"games")
    args=p.parse_args()
    print(json.dumps(result(args.host,args.day,args.folder),indent=2))
