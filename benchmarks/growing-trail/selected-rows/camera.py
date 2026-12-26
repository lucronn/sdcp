"""Compare complete player CPU and all RGB values consumed by the partial reader."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns
from unittest.mock import patch

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"route-layers"))
from benchmark import BOARDS, digest, packed, read, runtime, save, setup


def player_for(package, kit, board):
    player, trail, catalog, records, archive = setup(package, kit, board)
    import jpeg_rows
    assert Path(jpeg_rows.__file__).resolve() == runtime(package)/"jpeg_rows.py"
    return player, trail, catalog, records, archive


def actions(player, catalog, records, timed=False):
    answers, costs, differences = [], [], []
    for obs, row in records:
        if timed:
            start = thread_time_ns()
        reply = player.step(obs, catalog)
        if timed:
            costs.append(thread_time_ns()-start)
        action = [reply.tool, reply.params]
        answers.append([obs.frame, action])
        if action != [row["tool"], row["params"]]:
            differences.append(obs.frame)
    return dict(turns=len(answers), actions=sha256(json.dumps(answers, sort_keys=True).encode()).hexdigest(),
                different=len(differences), first_difference=next(iter(differences), None)), costs


def sample(package, kit, board, prefix):
    player, trail, catalog, records, archive = player_for(package, kit, board)
    checks, costs = actions(player, catalog, records, timed=True)
    raw = prefix.with_suffix(".json.gz")
    packed(raw, dict(frames=[o.frame for o,_ in records], ns=costs))
    save(prefix.with_suffix(".json"), dict(**checks, cpu_ns=sum(costs), raw=raw.name,
         raw_sha256=digest(raw), notebook=digest(package/"sdcp-contest.ipynb"), archive=digest(archive)))
    print(prefix.name, checks["different"], "different controls", round(sum(costs)/1e9, 3), "s", flush=True)


def pixels(package, kit, board, out):
    player, trail, catalog, records, archive = player_for(package, kit, board)
    grid = trail.Grid
    original_picture = trail.TrailPlayer.observe_picture
    original_full = trail.TrailPlayer.observe
    original_centers, original_decoder = grid.selected_centers, trail.read_bands
    counts = Counter()
    plans = Counter()
    expected, sampled = sha256(), sha256()
    calls = []
    current = {}
    def picture(self, jpeg, boxes, now):
        counts["changed_picture_calls"] += 1
        current["time"] = now
        return original_picture(self,jpeg,boxes,now)
    def full(self, rgb, boxes, now):
        counts["full_picture_reads"] += 1
        return original_full(self,rgb,boxes,now)
    def decode(jpeg,w,h,reduction,intervals):
        result = original_decoder(jpeg,w,h,reduction,intervals)
        current["packed"] = result
        return result
    def centers(self,jpeg):
        current["packed"]=None
        result=original_centers(self,jpeg)
        band=current["packed"]
        if result is None:
            counts["partial_declined"]+=1
            return None
        assert band is not None
        with Image.open(BytesIO(jpeg)) as im:
            rgb=np.asarray(im.convert("RGB"))
        reference=rgb[self.ys[:,None],self.xs]
        intervals, edge_rows, _=self.row_plan
        _, edge_columns=self.border_points
        actual_edges=np.asarray(band)[edge_rows,edge_columns]
        ref_edges=rgb[self.border_points]
        actual=actual_edges.tobytes()+result.tobytes()
        truth=ref_edges.tobytes()+reference.tobytes()
        expected.update(truth)
        sampled.update(actual)
        calls.append((round(current["time"]*20),sha256(jpeg).hexdigest(),sha256(actual).hexdigest(),sha256(truth).hexdigest()))
        counts["different_pixels"]+=int(np.any(result!=reference,axis=-1).sum()+np.any(actual_edges!=ref_edges,axis=-1).sum())
        counts["compared_points"]+=result.shape[0]*result.shape[1]+len(actual_edges)
        counts["partial_reads"]+=1
        counts["partial_rgb_bytes"]+=band.width*band.height*3
        counts["equivalent_full_rgb_bytes"]+=rgb.size
        plans[(rgb.shape[1],rgb.shape[0],band.height,len(intervals),result.shape[1],result.shape[0])]+=1
        return result
    with ExitStack() as stack:
        for owner, name, fn in ((trail.TrailPlayer,"observe_picture",picture),(trail.TrailPlayer,"observe",full),
                                (grid,"selected_centers",centers),(trail,"read_bands",decode)):
            stack.enter_context(patch.object(owner,name,fn))
        decisions,_=actions(player,catalog,records)
    frames={round(t*20):data for obs,_ in records for t,data in obs.frames}
    ticks=sorted(frames)
    counts["delivered_frames"]=len(ticks)
    counts["adjacent_identical"]=sum(frames[a]==frames[b] for a,b in zip(ticks,ticks[1:]) if b==a+1)
    entries=[dict(width=w,height=h,packed_rows=r,intervals=i,columns=x,rows=y,reads=c)
             for (w,h,r,i,x,y),c in sorted(plans.items())]
    ledger=out/f"{board}-pixels.json.gz"
    packed(ledger,calls)
    report=dict(**decisions,counts=counts,plans=entries,expected_rgb=expected.hexdigest(),partial_rgb=sampled.hexdigest(),
                frames_sha256=digest(ledger),notebook=digest(package/"sdcp-contest.ipynb"),archive=digest(archive))
    save(out/f"{board}-pixels.json",report)
    print(board,counts,flush=True)


def compare(previous,candidate,kit,out):
    out.mkdir(parents=True)
    pkgs={"previous":previous,"candidate":candidate}
    for role,pkg in pkgs.items():
        pin=read(HERE/("release.json" if role=="previous" else "candidate.json"))
        assert digest(pkg/"sdcp-contest.ipynb")==pin["notebook"]
    suite={}
    for i,board in enumerate(BOARDS):
        pairs=[]
        for rep in range(3):
            roles=list(pkgs)
            if (i+rep)%2:
                roles.reverse()
            pair={}
            for role in roles:
                prefix=out/f"{board}-{rep+1}-{role}"
                subprocess.run([sys.executable,__file__,"sample",pkgs[role],kit,board,prefix],check=True)
                pair[role]=read(prefix.with_suffix(".json"))
            pairs.append(pair)
        subprocess.run([sys.executable,__file__,"pixels",candidate,kit,board,out],check=True)
        audit=read(out/f"{board}-pixels.json")
        med={role:median(pair[role]["cpu_ns"] for pair in pairs) for role in pkgs}
        pct=100*(1-med["candidate"]/med["previous"])
        c=audit["counts"]
        exact=(audit["partial_rgb"]==audit["expected_rgb"] and c["different_pixels"]==0 and audit["different"]==0
               and all(r["actions"]==audit["actions"] and r["turns"]==2999 and r["different"]==0 for p in pairs for r in p.values()))
        assert c["partial_reads"]+c["full_picture_reads"]==c["changed_picture_calls"]
        coverage=c["partial_reads"]/c["changed_picture_calls"]
        suite[board]=dict(samples=pairs,median_cpu_ns=med,complete_cpu_reduction_pct=pct,
                          coverage=coverage,exact=exact,passed=exact and coverage>=.9 and pct>=20,pixels=audit)
        print(board,round(pct,2),"% lower CPU",exact,flush=True)
    save(out/"results.json",dict(platform=platform.platform(),python=platform.python_version(),boards=suite))


def hosted(out):
    from hosted import stage
    previous,candidate,kit=stage(out,study=HERE,test_name="test_trail_rows.py")
    compare(previous,candidate,kit,out/"evidence")
    subprocess.run([sys.executable,HERE/"boundaries.py",previous,candidate,kit,out/"evidence/boundaries.json"],check=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    for name,fields in (("sample",("package","kit","board","prefix")),("pixels",("package","kit","board","out")),
                        ("compare",("previous","candidate","kit","out")),("hosted",("out",))):
        cmd=sub.add_parser(name)
        for field in fields:
            cmd.add_argument(field,type=str if field=="board" else lambda s:Path(s).resolve())
    args=vars(p.parse_args())
    globals()[args.pop("mode")](**args)
