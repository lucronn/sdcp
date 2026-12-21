"""Compare the uncredited Linux pair with the same two positions in the scored Mac game."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import runpy
import tarfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def read(path):
    return json.loads(path.read_bytes())


def evidence(study, repo, make=False):
    cards=repo/"benchmarks/card-pairs"
    mac=cards/"brief-faces"
    assemble=runpy.run_path(str(mac/"verify.py"))["reassemble"]
    icons=runpy.run_path(str(cards/"picture-reuse/align_faces.py"))["aligned_icons"]
    from pictured_matches import CENTERS, centered_face, native_point, vacant
    match, = [m for m in read(mac/"trial-fresh/pairs.json")["matches"] if m["cells"]==[7,2]]
    faces=match["both_faces"]
    gone=match["both_vacant"]
    ticks=[faces,faces+1,gone,gone+1,540]
    clocks, controls, pictures = {},{},{}
    with TemporaryDirectory() as temp:
        for label,folder in (("mac",mac),("linux",study)):
            full=Path(temp)/(label+".tar")
            files,packets=assemble(folder/"trial-fresh", folder/"parent-fresh/capture.tar.gz",full)
            controls[label]=[(r["frame"],r["tool"],r["params"]) for r in map(json.loads,files["turns.jsonl"].splitlines())]
            clock={round(20*t):k for packet in packets for t,k in packet["recent"]}
            clocks[label]={str(t):clock[t] for t in ticks}
            with tarfile.open(full) as bundle:
                pictures[label]={t:Image.open(BytesIO(bundle.extractfile("pictures/"+clock[t]+".jpg").read())).convert("RGB") for t in ticks}
    assert controls["linux"]==controls["mac"] and len(controls["linux"])==299
    rows=[]
    for tick in [faces,faces+1]:
        by_host={}
        for host in ("mac","linux"):
            by_host[host]=[centered_face(pictures[host][tick],i,True) for i in match["cells"]]
        agreements=[bool(icons(a,b,True)) for a,b in zip(by_host["mac"],by_host["linux"],strict=True)]
        across=[round(float(np.abs(a-b).mean()),3) for a,b in zip(by_host["mac"],by_host["linux"],strict=True)]
        assert all(agreements) and icons(*by_host["mac"],True) and not icons(*by_host["linux"],True)
        rows.append(dict(game_s=tick/20, corresponding_icons_match=agreements,
                         mean_absolute_difference_by_card=across, mac_pair_match=True, linux_pair_match=False))
    for tick in [gone,gone+1,540]:
        assert all(vacant(centered_face(pictures[host][tick],i)) for i in match["cells"] for host in ("linux","mac"))
    report=dict(same_controls=299, mac_match=match, compared_faces=rows,
                both_centers_empty_s=[gone/20,(gone+1)/20], original_frames=clocks)
    summary=study/"bus-evidence.json"
    if make:
        summary.write_text(json.dumps(report,indent=2)+"\n")
    else:
        assert read(summary)==report
    canvas=Image.new("RGB",(872,422),"#f6f3ed")
    draw=ImageDraw.Draw(canvas)
    title=ImageFont.truetype(str(repo/"site/fonts/barlow-semibold.ttf"),25)
    caption=ImageFont.truetype(str(repo/"site/fonts/dm-sans.ttf"),16)
    for idx, (tick,label) in enumerate([(faces,"Two matching buses"),(540,"Both squares have cleared")]):
        pic=pictures["linux"][tick]
        x=12+idx*432
        canvas.paste(pic.resize((420,350),Image.Resampling.LANCZOS),(x,46))
        draw.text((x,8),label,font=title,fill="#1c292e")
        for i in match["cells"]:
            cx,cy=native_point(*CENTERS[i],pic.size)
            left,top=x+cx//2-33,46+cy//2-33
            draw.rectangle((left,top,left+66,top+66),outline="#006e67",width=2)
        draw.text((x,399),f"{tick/20:.2f} game seconds",font=caption,fill="#34454d")
    path=study/"linux-buses.png"
    if make:
        canvas.save(path)
    else:
        # FreeType rasterization varies across platforms. Verify the game panels, separate from the type.
        original=Image.open(path).convert("RGB")
        assert original.size==canvas.size
        for x in (12,444):
            a,b=[np.asarray(img.crop((x,46,x+420,396)),dtype=np.int16) for img in (canvas,original)]
            assert np.abs(a-b).mean()<0.5
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study",type=Path)
    cli.add_argument("repo",type=Path)
    cli.add_argument("--make",action="store_true")
    args=cli.parse_args()
    print(json.dumps(evidence(args.study.resolve(),args.repo.resolve(),args.make),indent=2))
