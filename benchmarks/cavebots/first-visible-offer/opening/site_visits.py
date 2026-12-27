"""On a repeat of the later-only April game, read the sites it exposed after its last payment."""
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent


def collect(source,kit,book,original,output):
    recorded=[json.loads(line) for line in (original/"turns.jsonl").read_text().splitlines()]
    last_payment=max(r["frame"] for r in recorded if "cave_build_spend" in r)
    sites={tuple(e["point"]):r["frame"] for r in recorded if r["frame"]>last_payment
           and (e:=r.get("dig_outcome",{})).get("outcome")=="excavated" and e["kind"]=="hard"}
    sys.path[:0]=[str(source),str(kit)]
    os.environ.update(GGA_ROOT=str(kit),GGA_HEADLESS="1",GGA_GAMES="cavebots",GGA_MINUTES="1.5")
    import practice_notebook
    from PIL import Image
    from cave_practice import read_scene, cave_number, cave_tooltip, CAVE_RECIPES, CAVE_SITE
    original_record=practice_notebook.Observations.record
    visits=[]
    active=None
    exact=0

    def observe(witness,log,packet,reply,elapsed_ms):
        nonlocal active,exact
        original_record(witness,log,packet,reply,elapsed_ms)
        frame=packet["frame"]
        row=recorded[exact]
        key=sha256(packet["image"]).hexdigest()
        assert (row["frame"],row["image_sha256"],row["tool"],row["params"])==(frame,key,reply["tool"],reply["params"])
        exact+=1
        if active is not None and frame>active["move_frame"]:
            if frame-active["move_frame"] <= 32 and (packet.get("held") or {}).get("pointer")==active["pointer"]:
                if frame==active["move_frame"]+4:
                    receipt=packet["last_action"]
                    assert receipt["ok"] and receipt["tool"]=="move" and active["move_frame"]<receipt["run_frame"]<=frame
                scene,image,hud=read_scene(packet["image"],resource_first=False)
                point=tuple(active["hover"])
                label=cave_tooltip(image,point,(8,34),CAVE_SITE) if scene=="battle" else None
                recipe=cave_tooltip(image,point,(64,56),CAVE_RECIPES) if label=="site" else None
                balance=[cave_number(hud,x) for x in (123,416,749)] if scene=="battle" else None
                active["pictures"].append(dict(frame=frame,photo=key,site=label,recipe=recipe,balances=balance))
                if len(active["pictures"])==4:
                    # Keep the fourth post-move picture for a separate human read.
                    (output/f"visit-{active['move_frame']}.jpg").write_bytes(packet["image"])
            else:
                active=None
        if reply["tool"] not in ("skip","noop"):
            active=None
        if reply["tool"]=="move":
            with Image.open(BytesIO(packet["image"])) as img:
                w,h=img.size
            x,y=reply["params"]["x"],reply["params"]["y"]
            point=(round(x*960/w),round(y*540/h))
            candidates=[p for p,dug in sites.items() if dug<=frame and max(abs(a-b) for a,b in zip(point,p))<=12]
            if candidates:
                site,=candidates
                active=dict(site=site,hover=point,pointer=[x,y],move_frame=frame,pictures=[])
                visits.append(active)

    practice_notebook.Observations.record=observe
    try:
        practice_notebook.practice(SimpleNamespace(games="cavebots",minutes=1.5,notebook=book,output=output,
            practice_date=date(2032,4,7),practice_seed_salt="cave-offer-april7-v1",hash_frames=True,cave_digs=True,
            maze_motion=False,reuse_tool_catalog=True),kit)
    finally:
        practice_notebook.Observations.record=original_record
    assert exact==len(recorded)==449
    return dict(reproduced_moves_and_photos=exact,last_payment=last_payment,
                new_hard_sites=[dict(point=p,dug_frame=f) for p,f in sites.items()],visits=visits)


if __name__=="__main__":
    src,kit,book,original,output=[Path(x).resolve() for x in sys.argv[1:]]
    result=collect(src,kit,book,original,output)
    (output/"site-visits.json").write_text(json.dumps(result,indent=2)+"\n")
