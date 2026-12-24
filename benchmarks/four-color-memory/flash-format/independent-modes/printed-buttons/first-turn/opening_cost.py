"""Isolate configuration and alphabet decoding on two real organizer observations."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import py_compile
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns,thread_time_ns

HERE=Path(__file__).resolve().parent
VARIANTS={"first":("previous","previous"),"configuration":("trial","previous"),
          "encoding":("previous","trial"),"both":("trial","trial")}


def step(shadow,source,kit,folder):
    sys.path[:0]=[str(shadow),str(source),str(kit)]
    from agent import Agent
    from gga.protocol import Observation
    row=json.loads((folder/"pictures.json").read_bytes())[0]
    pictures={k:(folder/"pictures"/(k+".jpg")).read_bytes() for _,k in row["recent"]}
    assert all(sha256(data).hexdigest()==k for k,data in pictures.items())
    ob=Observation(image=pictures[row["image"]],elapsed_s=row["seconds"],frame=row["frame"],held=row["held"],
                   last_action={},info=row["info"],frames=[(t,pictures[k]) for t,k in row["recent"]])
    agent=Agent()
    wall,cpu=perf_counter_ns(),thread_time_ns()
    action=agent.step(ob,[])
    cpu=thread_time_ns()-cpu
    wall=perf_counter_ns()-wall
    return dict(cpu_ms=cpu/1e6,wall_ms=wall/1e6,action=[action.tool,action.params])


def measure(previous,trial,kit,records):
    pins=json.loads((HERE/"builds.json").read_bytes())
    sources={"previous":previous/"installed","trial":trial/"installed"}
    out={}
    with TemporaryDirectory() as temp:
        root=Path(temp)
        for name,(a,b) in VARIANTS.items():
            directory=root/name
            directory.mkdir()
            for role,key,file in ((a,"agent","agent.py"),(b,"button_print","button_print.py")):
                origin=sources[role]/file
                assert sha256(origin.read_bytes()).hexdigest()==pins[role][key]
                target=directory/file
                target.write_bytes(origin.read_bytes())
                py_compile.compile(str(target),doraise=True)
        for case in ("repeat-first","repair-hard"):
            folder=records/(case+"-trial")
            groups={v:[] for v in VARIANTS}
            for sample in range(8):
                order=list(VARIANTS)
                order=order[sample%4:]+order[:sample%4]
                for name in order:
                    cmd=[sys.executable,__file__,"--one",root/name,sources["previous"],kit,folder]
                    groups[name].append(json.loads(subprocess.check_output(cmd)))
            actions={json.dumps(row["action"],sort_keys=True) for rows in groups.values() for row in rows}
            assert len(actions)==1
            out[case]=dict(samples=groups,median_cpu_ms={name:median(v["cpu_ms"] for v in rows)
                                                         for name,rows in groups.items()})
    return out


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--one",nargs=4,type=Path)
    for field in ("previous","trial","kit","records","output"):
        cli.add_argument("--"+field,type=Path)
    a=cli.parse_args()
    if a.one:
        print(json.dumps(step(*a.one)))
    else:
        results=measure(a.previous,a.trial,a.kit,a.records)
        a.output.write_text(json.dumps(results,indent=2)+"\n")
        print({c:r["median_cpu_ms"] for c,r in results.items()})
