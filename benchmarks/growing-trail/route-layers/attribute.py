"""Exchange only the route function on one installed player; time the rest of the original turns."""
import argparse
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import subprocess
import sys
from time import thread_time_ns
from unittest.mock import patch

from benchmark import digest, save, setup
from compare_boards import module


def compare_routes(previous, candidate, kit, order, output):
    player, trail, catalog, records, archive = setup(previous, kit, "holdout")
    new = module(candidate/"source/growing_trail.py", "measured_candidate")
    funcs = {"A":trail.route, "B":new.route}
    labels = {"A":"previous","B":"candidate"}
    assert len(records)==2999
    results=[]
    for letter in order:
        player=type(player)()
        counts, spent=Counter(),Counter()
        inside=False
        def timed(label, function):
            def call(*args, **kwargs):
                nonlocal inside
                if inside:
                    return function(*args,**kwargs)
                inside=True
                start=thread_time_ns()
                try:
                    return function(*args,**kwargs)
                finally:
                    spent[label]+=thread_time_ns()-start
                    counts[label]+=1
                    inside=False
            return call
        components = [(trail,"route","route",funcs[letter]),
                      (trail.TrailPlayer,"observe","pictured_board",trail.TrailPlayer.observe),
                      (trail.Image.Image,"convert","jpeg_conversion",trail.Image.Image.convert),
                      (trail.np,"asarray","array_conversion",trail.np.asarray),
                      (trail,"avoid_small_region","check_room",trail.avoid_small_region),
                      (trail,"escape_turn","escape",trail.escape_turn)]
        whole=0
        matched=0
        with ExitStack() as stack:
            for owner, name, label, function in components:
                stack.enter_context(patch.object(owner,name,timed(label,function)))
            for obs,row in records:
                start=thread_time_ns()
                reply=player.step(obs,catalog)
                whole+=thread_time_ns()-start
                matched+=int((reply.tool,reply.params)==(row["tool"],row["params"]))
        assert matched==2999
        results.append(dict(route=labels[letter],matches=matched,full_ns=whole,components_ns=dict(spent),
                            residual_ns=whole-sum(spent.values()),calls=dict(counts)))
        print(order,labels[letter],round(whole/1e9,3),flush=True)
    save(output, dict(order=order, original_game=digest(archive),
                      previous_notebook=digest(previous/"sdcp-contest.ipynb"),
                      candidate_notebook=digest(candidate/"sdcp-contest.ipynb"), samples=results))


def hosted(root):
    from hosted import stage
    previous,candidate,kit=stage(root)
    out=root/"evidence"
    out.mkdir()
    for order in ("ABBA","BAAB"):
        subprocess.run([sys.executable,__file__,"one",previous,candidate,kit,order,out/(order+".json")],check=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    sub.add_parser("hosted").add_argument("root",type=lambda s:Path(s).resolve())
    one=sub.add_parser("one")
    for key in ("previous","candidate","kit","order","output"):
        one.add_argument(key,type=str if key=="order" else lambda s:Path(s).resolve())
    a=vars(p.parse_args())
    mode=a.pop("mode")
    (hosted if mode=="hosted" else compare_routes)(**a)
