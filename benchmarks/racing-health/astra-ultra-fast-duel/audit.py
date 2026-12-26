"""Verify original camera bytes, host receipts and the SDCP sensory readback for the broadcast."""
from argparse import ArgumentParser
from bisect import bisect_right
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image, ImageDraw
from model_lane import MODEL, EFFORT, TIER
from race import AGENT, BOOK, save


def read(path): return json.loads(path.read_bytes())


def lines(path): return [json.loads(line) for line in path.read_bytes().splitlines()]


class Camera:
    def __init__(self,folder):
        self.rows=lines(folder/"frames.jsonl")
        self.raw=(folder/"frames.mjpg").read_bytes()
        self.n=len(self.rows)

    def jpeg(self,tick):
        n,start,size,key,_=self.rows[tick-1]
        assert n==tick
        return self.raw[start:start+size]

    def validate(self):
        offset=0
        for f,start,size,key,_ in self.rows:
            assert start==offset and sha256(self.jpeg(f)).hexdigest()==key
            offset+=size
        assert offset==len(self.raw) and [r[0] for r in self.rows]==list(range(1,self.n+1))


def short_command(cmd):
    name,p=cmd["name"],cmd["arguments"]
    if name=="skip":return "skip()"
    if name=="press_key":return "press_key("+p["key"]+")"
    if name=="sequence":
        def leg(step):
            k="+".join(s.removeprefix("Arrow") for s in step["keys"]) or "none"
            return k+"×"+str(step["duration_frames"])
        return "sequence("+", ".join(leg(s) for s in p["steps"])+")"
    return name+"("+json.dumps(p,separators=(",",":"))+")"


def perception(rows,cam,folder,agent):
    player=agent.Agent()
    maps=folder/"observations"
    maps.mkdir(exist_ok=True)
    marks={}
    for row in rows:
        if row["shared_start"]:continue
        f=row["source"]
        raw=cam.jpeg(f)
        obs=SimpleNamespace(image=raw,history=[],frames=[],**row["context"])
        snapshot={}
        def wrap(fn):
            def traced(line,hazards,pickups,car,obs,speed=agent.TRACK_SPEED,**kw):
                if not snapshot:
                    snapshot.update(line=line.copy(),hazards=hazards.copy(),pickups=pickups.copy(),
                                    car=car,speed=speed,stage=fn.__name__)
                return fn(line,hazards,pickups,car,obs,speed,**kw)
            return traced
        # The fallback route has a different signature. Capture the pre-route color read too.
        orig=agent.race_colors
        colors_seen=[]
        def color_read(image):
            colors=orig(image); colors_seen.append(colors); return colors
        with ExitStack() as stack:
            stack.enter_context(patch.object(agent,"track_course",wrap(agent.track_course)))
            stack.enter_context(patch.object(agent,"race_colors",color_read))
            answer=player.step(obs,[])
        assert [answer.tool,answer.params]==[row["command"]["name"],row["command"]["arguments"]],f
        if not snapshot and colors_seen:
            colors=colors_seen[-1]
            snapshot.update(line=colors.line,hazards=colors.hazards,pickups=colors.pickups,
                            car=None,speed=None,stage="race_colors")
        board=Image.new("RGB",(256,256),"#091a20")
        description="The policy issued "+short_command(row["command"])+"."
        entry={"stage":snapshot.get("stage"),"caption":description}
        if snapshot:
            for name,color in (("line","#74edaa"),("pickups","#56b4ff"),("hazards","#ffae57")):
                board.paste(color,(0,0,256,256),snapshot[name])
            px=agent.scoring_stripe_center(snapshot["line"])
            boxes=agent.road_marks(snapshot["hazards"])
            car=snapshot["car"]
            if car:
                x,y,h=car;pen=ImageDraw.Draw(board)
                pen.rectangle((x-7,y-7,x+7,y+7),outline="#f6fafb",width=2)
                pen.line((x-4,y,x+4,y),fill="#f6fafb");pen.line((x,y-4,x,y+4),fill="#f6fafb")
                description=(f"Car at ({int(x)}, {int(y)}). "+(f"Stripe center at x={int(px)}. " if px is not None else "")+
                             f"{len(boxes)} orange marks in the planner view.")
            elif snapshot["stage"]=="race_colors":
                description="Read the color masks. "+short_command(row["command"])+"."
            entry.update(car=[float(i) for i in car] if car else None,
                         stripe_x=float(px) if px is not None else None,orange=len(boxes),speed=snapshot["speed"],caption=description)
        filename=f"{f:04d}.png";board.save(maps/filename)
        entry.update(map=filename,sha256=sha256((maps/filename).read_bytes()).hexdigest())
        marks[str(f)]=entry
    save(folder/"perception.json",marks)
    return marks


def audit(work,runtime,participant,out):
    sys.path[:0]=[str(participant/"installed"),str(runtime),str(runtime/"official")]
    import agent
    from race_trial import action
    from race_score import read_race_score,summarize_races
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==AGENT
    summary={};episodes={};firsts={}
    for arm in ("astra","sdcp"):
        folder=work/arm;cam=Camera(folder);cam.validate()
        result=read(folder/"result.json");ident=read(folder/"identity.json");decisions=lines(folder/"decisions.jsonl")
        assert result["frames"]==cam.n==1200 and result["game_s"]==60 and result["seed"]==996208181
        assert result["render"]["wall_capped_s"] is None and not result["render"]["input_timeouts"] and not result["render"]["hangs"]
        assert [(r["source"],r["command"]) for r in decisions[:2]]==[(n,{"name":"press_key","arguments":{"key":"Space"}}) for n in (4,8)]
        driving=decisions[2:];assert driving and all(not r["shared_start"] for r in driving)
        if arm=="astra":
            assert (ident["model"],ident["reasoningEffort"],ident["serviceTier"])==(MODEL,EFFORT,TIER)
            assert len({r["model_tool"]["call"] for r in driving})==len(driving)
        else:assert (ident["notebook"],ident["agent"])==(BOOK,AGENT)
        assert all(a["source"]<b["source"] for a,b in zip(decisions,decisions[1:]))
        for r in decisions:
            assert r["photo"]==cam.rows[r["source"]-1][3] and r["source"]<=r["sent"]<=r["returned"]<=cam.n
            assert r["format_error"] is None
            if arm=="astra" and not r["shared_start"]:
                t=r["model_tool"];assert t["name"]=="drive" and t["arguments"]["caption"]
                a=action(t["arguments"]["keys"])
                assert (a.tool,a.params)==(r["command"]["name"],r["command"]["arguments"])
            assert r["receipt"].get("ok") or r["receipt"].get("missed_end") or r["receipt"].get("error")=="episode is stopped"
        hud=[];cache={}
        for tick,_,_,key,_ in cam.rows:
            if key not in cache:cache[key]=read_race_score(agent.track_image(cam.jpeg(tick)))
            hud.append([tick,*cache[key]])
        score=summarize_races(hud);peak=score["best_visible"];assert peak is not None
        first_peak=next(tick for tick,_,value in hud if value==peak)
        save(folder/"hud.json",hud)
        durations=[r["milliseconds"] for r in driving]
        summary[arm]=dict(identity=ident,seconds=60,frames=cam.n,seed=result["seed"],calls=len(driving),
            applied=sum(bool(r["receipt"].get("ok")) for r in driving),median_ms=median(durations),
            p95_ms=sorted(durations)[ceil(.95*len(durations))-1],best=peak,peak_frame=first_peak,
            first_image=driving[0]["photo"],end_score=hud[-1][2],score=score)
        episodes[arm]=(decisions,cam)
        firsts[arm]=[cam.rows[k-1][3] for k in (4,8,12)]
    assert firsts["astra"]==firsts["sdcp"]
    marks=perception(*episodes["sdcp"],work/"sdcp",agent)
    summary["comparison"]=dict(matching_start_frames=[4,8,12],matching_start_hashes=firsts["astra"],
        sdcp_replayed=len(marks),fps=20,seconds=60,excluded_start_calls=2,seed=996208181,
        timing="First dispatch to the hosted drive call, or local Agent.step return. Both include command generation; hosted timing also includes transport and its public caption.")
    save(out/"results.json",summary)
    transcript=[]
    for arm,(rows,cam) in episodes.items():
        for row in rows:
            if row["shared_start"]:caption="Shared start. Press Space."
            elif arm=="astra":caption=row["model_tool"]["arguments"]["caption"]
            else:caption=marks[str(row["source"])]["caption"]
            transcript.append(dict(driver=arm,source=row["source"],sent=row["sent"],returned=row["returned"],
                source_sha256=row["photo"],source_seconds=row["source"]/20,sent_seconds=row["sent"]/20,
                returned_seconds=None if row["receipt"].get("missed_end") else row["returned"]/20,
                milliseconds=row["milliseconds"],caption=caption,
                model_tool=row.get("model_tool"),command=row["command"],receipt=row["receipt"],shared_start=row["shared_start"]))
    transcript.sort(key=lambda r:(r["returned"],r["driver"]))
    save(out/"transcript.json",transcript)
    parts=["# Public race transcript","", "One minute at 20 frames per second. Astra's caption is the public text of its drive call. SDCP's caption reports its measured planner inputs. Each row links the input frame to its returned command. The JSON includes complete arguments, camera hashes and organizer receipts. [Machine-readable transcript](transcript.json)",""]
    for arm,label in (("astra","GPT-6.3 Astra · Ultra + Fast"),("sdcp","SDCP · local racing policy")):
        parts.extend(["## "+label,"","| Picture time | Call returned | Public caption | Requested game command | Applied at |","| ---: | ---: | --- | --- | ---: |"])
        for r in (x for x in transcript if x["driver"]==arm):
            caption=r["caption"].replace("|","\\|").replace("\n"," ")
            prefix=("drive("+r["model_tool"]["arguments"]["keys"]+") → " if r["model_tool"] else "")
            rec=r["receipt"]; applied=f'{rec["frame"]/20:.2f}s' if rec.get("ok") else "After finish"
            returned=(f'{r["returned_seconds"]:.2f}s' if r["returned_seconds"] is not None
                      else f'After finish ({r["milliseconds"]/1000:.2f}s after dispatch)')
            parts.append(f'| {r["source_seconds"]:.2f}s | {returned} | {caption} | `{prefix}{short_command(r["command"])}` | {applied} |')
        parts.append("")
    (out/"transcript.md").write_text("\n".join(parts).rstrip()+"\n")
    print({r:{k:v[k] for k in ("calls","applied","best","median_ms")} for r,v in summary.items() if r!="comparison"})


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","runtime","participant","out"):p.add_argument(k,type=lambda s:Path(s).resolve())
    args=p.parse_args();audit(args.work,args.runtime,args.participant,args.out)
