"""Run two independent organizer games. Only the public move and observation records leave each lane."""
from argparse import ArgumentParser
from dataclasses import fields, replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

from model_lane import ModelLane

BOOK = "a60381c8f06a3924ddf6f38abbe0ad873b0498484e14d8b27f39efa4a49ee176"
AGENT = "611e5c227aa169344376602381a543ff0a061446b1f16a5286791cf13b9225c2"


def save(path, data):
    path.write_text(json.dumps(data, indent=2)+"\n")


def play(arm, dest, runtime, participant):
    sys.path.insert(0,str(runtime))
    from race_trial import Action, EpisodeEnded, Game, Pictures, action, js, validate
    sys.path.insert(0,str(participant/"installed"))
    import agent
    assert sha256((participant/"sdcp-contest.ipynb").read_bytes()).hexdigest()==BOOK
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==AGENT
    dest.mkdir(parents=True)
    model = None
    if arm=="astra":
        model=ModelLane(dest/"empty-workspace")
        save(dest/"identity.json",model.identity)
        warmup=model.move(None,"Before the game, check the connection. Call drive with KEEP and caption Ready.")
        model.acknowledge(warmup,{"warmup":True})
        save(dest/"warmup.json",{k:v for k,v in warmup.items() if k!="rpc"})
    else:
        player=agent.Agent()
        save(dest/"identity.json",{"notebook":BOOK,"agent":AGENT})
    pictures=Pictures(dest)
    game=Game("off_line")
    browser=game._browser
    pictures.attach(browser)
    try:
        game.initialize({"minutes":1})
        with (dest/"decisions.jsonl").open("x") as tape:
            while not game.is_terminal():
                obs=game.get_observation()
                if obs.info.get("remaining_s")==0 or obs.frame>=1200:break
                limited=replace(obs,frames=[],history=[])
                context={f.name:getattr(limited,f.name) for f in fields(limited) if f.name not in ("image","history","frames")}
                dispatch_tick=browser.episode_frame
                call=None
                error=None
                if obs.frame<=8:
                    move=Action("press_key",{"key":"Space"})
                    duration=None
                elif model:
                    prompt="Choose the move from this image and public organizer observation. "+json.dumps(context,separators=(",",":"))
                    call=model.move(obs.image,prompt)
                    duration=call["dispatch_ms"]
                    try:
                        move=action(call["arguments"]["keys"])
                        validate(move.tool,move.params,obs.info["width"],obs.info["height"])
                    except (ValueError,TypeError) as e:
                        error=str(e)
                        move=Action("skip",{})
                else:
                    start=perf_counter()
                    move=player.step(limited,[])
                    duration=(perf_counter()-start)*1000
                returned_tick=browser.episode_frame
                if game.is_terminal():receipt={"missed_end":True}
                else:
                    try:receipt=game.handle_tool(move.tool,move.params)
                    except EpisodeEnded:receipt={"missed_end":True}
                row={"source":obs.frame,"sent":dispatch_tick,"returned":returned_tick,"photo":sha256(obs.image).hexdigest(),
                     "context":context,"shared_start":obs.frame<=8,"milliseconds":duration,
                     "command":{"name":move.tool,"arguments":move.params},"receipt":receipt,"format_error":error}
                if call:row["model_tool"]={k:v for k,v in call.items() if k!="rpc"}
                js(tape,row)
                if call:model.acknowledge(call,receipt)
        pictures.finish()
        result={"arm":arm,"seed":browser.seed,"frames":pictures.next-1,"game_s":browser.episode_frame/20,
                "render":game.render_stats,"gateway":dict(game.cadence_stats)}
        save(dest/"result.json",result)
        print(arm,result["frames"],result["game_s"],flush=True)
    finally:
        game.stop()
        if model:model.close()


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("arm",choices=["sdcp","astra"])
    for name in ("dest","runtime","participant"):p.add_argument(name,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    play(a.arm,a.dest,a.runtime,a.participant)
