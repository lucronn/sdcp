"""Inspect the actual mask and replay a temporarily obscured copy of the opening."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from unittest.mock import patch

from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from audit_camera import inside, menu_boxes, pad_boxes, read


def inspect(package, kit, folder, role, site=None):
    source=package/"installed"
    sys.path[:0]=[str(source),str(kit)]
    from agent import Agent,component_boxes
    from flash_sequence import MenuGrowingPattern,thumbnail
    from gga.protocol import Observation
    assert sha256((source/"flash_sequence.py").read_bytes()).hexdigest()==read(HERE/"builds.json")[role]["flash_sequence"]
    row=read(folder/"pictures.json")[0]
    jpeg=(folder/"pictures"/(row["image"]+".jpg")).read_bytes()
    assert sha256(jpeg).hexdigest()==row["image"]
    pic=thumbnail(jpeg)
    shapes=[]
    def components(mask):
        if site is not None:
            mask.save(site/"mask.png")
        boxes=component_boxes(mask)
        total=mask.width*mask.height
        for box in boxes:
            l,t,r,b=box
            w,h=r-l,b-t
            if not (.012*total<=w*h<=.22*total and .55<=w/h<=1.8):
                continue
            rect=mask.crop(box)
            center=(w-1)//2,(h-1)//2
            ink=rect.histogram()[255]
            attached=0
            bounds=None
            if rect.getpixel(center):
                ImageDraw.floodfill(rect,center,128)
                attached=rect.histogram()[128]
                bounds=rect.point([255 if i==128 else 0 for i in range(256)]).getbbox()
            shapes.append(dict(box=box,full_area=w*h,foreground=ink,center_connected=attached,
                               connected_extent=bounds))
        return boxes
    centers=MenuGrowingPattern(components,None).locate(pic)
    with patch("agent.trace_components",return_value=None):
        portable_centers=MenuGrowingPattern(component_boxes,None).locate(pic)
    assert centers==portable_centers
    with Image.open(BytesIO(jpeg)) as image:
        pads=pad_boxes(image)
        buttons=menu_boxes(image,min(bounds[1] for bounds in pads.values()))
        native=image.copy()
    if site is not None:
        assert role=="trial" and len(centers)==4 and len(shapes)==5
        (site/"opening.jpg").write_bytes(jpeg)
        (site/"regions.json").write_text(json.dumps(dict(opening=row["image"],small=pic.size,
                  source=native.size,regions=shapes,accepted=centers),indent=2)+"\n")
    experiments={}
    for name,(l,t,r,b) in pads.items():
        partial=native.copy()
        ImageDraw.Draw(partial).rectangle((l-18,t-18,r+18,b+18),fill=partial.getpixel((0,0)))
        stream=BytesIO()
        partial.save(stream,format="JPEG",quality=90)
        covered=stream.getvalue()
        calls=[]
        original=MenuGrowingPattern.locate
        def counted(self,small):
            points=original(self,small)
            calls.append(len(points))
            return points
        player=Agent()
        history=[]
        batches=[[covered]*4,[covered]*4,[covered]*3+[jpeg],[jpeg]*4]
        ack={}
        with patch.object(MenuGrowingPattern,"locate",counted):
            for i,batch in enumerate(batches):
                frame=(i+1)*4
                times=[((i*4+j+1)/20,data) for j,data in enumerate(batch)]
                obs=Observation(image=batch[-1],elapsed_s=frame/20,frame=frame,held=row["held"],
                                frames=times,last_action=ack,info={**row["info"],"remaining_s":30-frame/20})
                count=len(calls)
                act=player.step(obs,None)
                history.append(dict(frame=frame,tool=act.tool,point=act.params,new_scans=calls[count:]))
                ack=dict(tool=act.tool,ok=True,received_frame=frame+1,run_frame=frame+1,frame=frame+4)
        target="Hard Mode" if "Hard Mode" in row["info"]["controls"] else "Easy Mode"
        correct=any(v["tool"]=="click" and inside(v["point"],buttons[target]) for v in history)
        experiments[name]=dict(covered_sha256=sha256(covered).hexdigest(),turns=history,correct_click=correct)
    return dict(opening=row["image"],size=native.size,small_size=pic.size,components=shapes,centers=centers,
                portable_centers=portable_centers,
                obscured_replay=experiments)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for field in ("package","kit","folder","output"):
        cli.add_argument(field,type=Path)
    cli.add_argument("--role",choices=("previous","trial"),required=True)
    cli.add_argument("--site",type=Path)
    a=cli.parse_args()
    result=inspect(a.package,a.kit,a.folder,a.role,a.site)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
