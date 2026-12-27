"""Measure the initial menu decision on identical original pictures on one host."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
from platform import machine,python_version,system
from statistics import median
import subprocess
import sys
from time import perf_counter_ns,process_time_ns
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
CASES=("mac-wide","ubuntu-wide","mac-narrow","ubuntu-narrow")


def load_cases(mac,ubuntu):
    inputs={}
    for name in CASES:
        os_name,size=name.split("-")
        folder=(mac if os_name=="mac" else ubuntu)/("selected-"+size)
        camera=json.loads((folder/"pictures.json").read_bytes())[0]
        data=(folder/"pictures"/(camera["image"]+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==camera["image"] and camera["frame"]==4
        inputs[name]=dict(info=camera["info"],elapsed_s=camera["seconds"],frame=camera["frame"],image=data,
                          last_action={},held={"keys":[],"buttons":[],"pointer":None})
    return inputs


def serve(installed,mac,ubuntu):
    sys.path.insert(0,str(installed))
    import agent
    cases=load_cases(mac,ubuntu)
    original=agent.locate_game_label
    calls=[]
    def counted(image,label,*args,**kwargs):
        calls.append({"width":image.width,"height":image.height,"label":label})
        return original(image,label,*args,**kwargs)
    for line in sys.stdin:
        case,trace=json.loads(line)
        calls.clear()
        agent.locate_game_label=counted if trace else original
        obs=SimpleNamespace(**cases[case])
        start=perf_counter_ns()
        cpu=process_time_ns()
        action=agent.UnfamiliarGame().decide(obs)
        nanos=process_time_ns()-cpu
        wall=perf_counter_ns()-start
        print(json.dumps({"action":action,"cpu_ns":nanos,"wall_ns":wall,"word_matcher":calls}),flush=True)


def measure(old,new,mac,ubuntu):
    pins=json.loads((HERE/"archived-openers.json").read_bytes())
    roles=("first","revised")
    data={}
    with ExitStack() as stack:
        workers={role:stack.enter_context(subprocess.Popen([sys.executable,"-B",__file__,"--serve",folder,mac,ubuntu],
                                 stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)) for role,folder in zip(roles,(old,new))}
        def request(role,case,trace=False):
            proc=workers[role]
            proc.stdin.write(json.dumps([case,trace])+"\n")
            proc.stdin.flush()
            result=json.loads(proc.stdout.readline())
            expected=pins[case][role]
            assert result["action"]==[expected["tool"],expected["params"]]
            return result
        try:
            for case in CASES:
                data[case]={"image":pins[case]["first"]["image"],"trace":{},"pairs":[]}
                for role in roles:
                    data[case]["trace"][role]=request(role,case,True)["word_matcher"]
            for round_no in range(21):
                for j,case in enumerate(CASES):
                    ordered=roles if (round_no+j)%2==0 else reversed(roles)
                    pair={}
                    for role in ordered:
                        sample=request(role,case)
                        pair[role]={k:sample[k] for k in ("cpu_ns","wall_ns")}
                    data[case]["pairs"].append(pair)
        finally:
            for proc in workers.values():
                proc.stdin.close()
    for result in data.values():
        result["median_cpu_ms"]={role:median(r[role]["cpu_ns"] for r in result["pairs"])/1e6 for role in roles}
        result["median_wall_ms"]={role:median(r[role]["wall_ns"] for r in result["pairs"])/1e6 for role in roles}
        result["word_matcher_pixels"]={role:sum(c["width"]*c["height"] for c in result["trace"][role]) for role in roles}
    return {"system":system(),"machine":machine(),"python":python_version(),"alternating_pairs_per_image":21,"cases":data}


if __name__=="__main__":
    if sys.argv[1]=="--serve":
        serve(*(Path(a) for a in sys.argv[2:]))
    else:
        print(json.dumps(measure(*(Path(a).resolve() for a in sys.argv[1:])),indent=2))
