"""Compare the two frozen menu readers on the original recorded Mac and Ubuntu openings."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

from PIL import Image

HERE = Path(__file__).resolve().parent


def read_once(package,picture,label,role):
    source = package/"installed" if (package/"installed").is_dir() else package/"source"
    sys.path.insert(0,str(source))
    import agent
    pins=json.loads((HERE/"builds.json").read_bytes())[role]
    assert sha256((source/"agent.py").read_bytes()).hexdigest() == pins["agent"]
    if role=="trial":
        assert sha256((source/"button_print.py").read_bytes()).hexdigest() == pins["button_print"]
    jpeg=picture.read_bytes()
    assert sha256(jpeg).hexdigest() == picture.stem
    times=[]
    for _ in range(5):
        start=perf_counter_ns()
        response=agent.pictured_mode_start(jpeg,label)
        times.append((perf_counter_ns()-start)/1e6)
    result=dict(cold_ms=times[0],warm_ms=times[1:],point=response)
    if role == "trial":
        from button_print import button_faces,printed_label
        small=agent.game_thumbnail(jpeg,320)
        panels=[]
        with Image.open(BytesIO(jpeg)) as im:
            sx,sy=im.width/small.width,im.height/small.height
            for left,top,right,bottom in button_faces(small,agent.component_boxes):
                w,h=right-left,bottom-top
                box=(round((left+w*.08)*sx),round((top+h*.18)*sy),round((right-w*.08)*sx),round((bottom-h*.18)*sy))
                panels.append(dict(box=box,text=printed_label(im.crop(box).convert("L"))))
        result.update(native_size=im.size,small_size=small.size,panels=panels)
    return result


def compare(root,previous,trial):
    cases={}
    for host in ("mac","ubuntu"):
        records=root if host=="mac" else root/"linux-games"
        for name in ("easy","hard","wide-easy","wide-hard"):
            folder=records/(name+"-trial")
            key=json.loads((folder/"pictures.json").read_bytes())[0]["image"]
            picture=folder/"pictures"/(key+".jpg")
            label="Easy Mode" if name.endswith("easy") else "Hard Mode"
            case={"opening":key,"label":label,"previous":[],"trial":[]}
            for i in range(6):
                passes=[("previous",previous),("trial",trial)]
                for role,package in passes if i%2==0 else reversed(passes):
                    call=[sys.executable,__file__,"--one",str(package),str(picture),label,role]
                    case[role].append(json.loads(subprocess.check_output(call)))
            cases[host+"-"+name]=case
    return cases


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--one",nargs=4)
    cli.add_argument("--records",type=Path)
    cli.add_argument("--previous",type=Path)
    cli.add_argument("--trial",type=Path)
    cli.add_argument("--output",type=Path)
    a=cli.parse_args()
    if a.one:
        package,picture,label,role=a.one
        print(json.dumps(read_once(Path(package),Path(picture),label,role)))
    else:
        cases=compare(a.records,a.previous,a.trial)
        a.output.write_text(json.dumps(cases,indent=2)+"\n")
        for r in ("previous","trial"):
            print(r,median(x["cold_ms"] for c in cases.values() for x in c[r]))
