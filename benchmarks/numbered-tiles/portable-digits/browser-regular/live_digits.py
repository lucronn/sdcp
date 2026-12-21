"""Play the frozen notebooks on the two registered upstream Fifteen seeds."""
import argparse
import asyncio
import base64
from contextlib import redirect_stdout
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from board_profile import NAMES, stage


def actor(modules, sdk):
    sys.path[:0]=[str(modules),str(sdk)]
    from PIL import ImageFont
    from agent import Agent
    from gga.protocol import Observation
    for name in NAMES:
        try:
            ImageFont.truetype(name,40)
        except OSError:
            continue
        raise ValueError("Named system font loaded in the minimal participant: "+name)
    with redirect_stdout(sys.stderr):
        player=Agent()
    print('{"ready":true}',flush=True)
    for raw in sys.stdin:
        data=json.loads(raw)
        jpeg=base64.b64decode(data.pop("jpeg"))
        with redirect_stdout(sys.stderr):
            action=player.step(Observation(jpeg,**data),None)
        print(json.dumps(dict(tool=action.tool,params=action.params)),flush=True)


def answer(process, observation):
    packet=dict(jpeg=base64.b64encode(observation.image).decode(),elapsed_s=observation.elapsed_s,
                info=observation.info,held=observation.held,last_action=observation.last_action,frame=observation.frame)
    process.stdin.write(json.dumps(packet,separators=(",",":"))+"\n")
    process.stdin.flush()
    line=process.stdout.readline()
    if not line:
        raise RuntimeError(f"Participant pipe closed with status {process.poll()}")
    return json.loads(line)


def clicked_position(board, side, x, y, width, first_y):
    column=round((x-width//2+24*(side-1))/48)
    row=round((y-first_y)/48)
    if not (0<=column<side and 0<=row<side):
        return None
    return row*side+column


async def game(root, output, role, side, seed, width):
    from original_fixture import SeededBrowser, reference, decode, observation
    book=root/(role+".ipynb")
    known=json.loads((root/"frozen.json").read_bytes())[role]
    assert sha256(book.read_bytes()).hexdigest()==known
    folder=output/f"{role}-{side}"
    folder.mkdir()
    pictures=folder/"pictures";pictures.mkdir()
    ref=await reference(side,width,output)
    browser=SeededBrowser(side,"%23"+str(seed),width)
    history=[]
    start=time.monotonic()
    result=dict(notebook=known,role=role,side=side,seed=seed,width=width,finished=False,
                problems=[],turns=0,legal_moves=0)
    try:
        with TemporaryDirectory() as temp, (folder/"participant.log").open("x") as log:
            work=Path(temp)
            modules=stage(book,work/"modules")
            empty=work/"empty";(empty/"fonts").mkdir(parents=True)
            env=dict(os.environ,XDG_DATA_HOME=str(empty),XDG_DATA_DIRS=str(empty),
                     PYTHONPATH="",PYTHONUNBUFFERED="1")
            native=next(c for c in json.loads(book.read_bytes())["cells"] if c["id"]=="native-helpers")
            subprocess.run([sys.executable,"-c","".join(native["source"])],cwd=modules,
                           stdout=log,stderr=subprocess.STDOUT,env=env,check=True)
            proc=subprocess.Popen([sys.executable,Path(__file__).resolve(),"--actor",modules,root/"sdk"],
                           cwd=modules,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,text=True)
            try:
                assert json.loads(proc.stdout.readline())=={"ready":True}
                await browser.start()
                await browser.inputs.advance(12)
                previous={}
                expected=None
                for _ in range(350):
                    jpeg=await browser._capture()
                    key=sha256(jpeg).hexdigest()
                    photo=pictures/(key+".jpg")
                    if not photo.exists():
                        photo.write_bytes(jpeg)
                    board=decode(jpeg,side,width,ref)
                    view=observation(browser,jpeg,previous)
                    action=answer(proc,view)
                    row=dict(frame=view.frame,seconds=view.elapsed_s,jpeg=key,board=board,action=action,previous=previous)
                    history.append(row)
                    result["turns"]=len(history)
                    if sorted(board)!=list(range(side*side)):
                        result["problems"].append("independent observer could not read the whole board")
                        break
                    if expected is not None and board!=expected:
                        result["problems"].append("next board differs from the preceding applied move")
                        break
                    if board==[*range(1,side*side),0] and action["tool"]=="skip":
                        result["finished"]=True
                        break
                    expected=board.copy()
                    if action["tool"]=="click":
                        cell=clicked_position(board,side,action["params"]["x"],action["params"]["y"],width,ref[0])
                        blank=board.index(0)
                        if cell is None or abs(cell//side-blank//side)+abs(cell%side-blank%side)!=1:
                            result["problems"].append("participant clicked a nonadjacent square")
                            break
                        expected[blank],expected[cell]=expected[cell],expected[blank]
                        row["clicked_cell"]=cell
                        result["legal_moves"]+=1
                    elif action["tool"]!="skip":
                        result["problems"].append("participant requested an unsupported control")
                        break
                    previous=await browser.inputs.start_at_point(action["tool"],action["params"])
                    if previous.get("ok") is False or previous.get("dropped") or previous.get("error"):
                        result["problems"].append("organizer did not accept the control")
                        break
                    await browser.inputs.advance(4,hold_last=True)
            finally:
                proc.stdin.close()
                proc.wait(timeout=20)
                if proc.returncode:
                    result["problems"].append(f"participant exited {proc.returncode}")
    except Exception as error:
        result["problems"].append(f"runner error: {type(error).__name__}: {error}")
        raise
    finally:
        await browser.close()
        (folder/"turns.jsonl").write_text("".join(json.dumps(row,separators=(",",":"))+"\n" for row in history))
        result["wall_s"]=round(time.monotonic()-start,3)
        result["game_s"]=history[-1]["seconds"] if history else None
        result["initial"]=history[0]["board"] if history else None
        result["final"]=history[-1]["board"] if history else None
        (folder/"result.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result),flush=True)


async def main(root):
    root=root.resolve()
    os.environ.update(GGA_HEADLESS="1",GGA_ROOT=str(root/"fixture"))
    sys.path[:0]=[str(root/"fixture"),str(root/"candidate")]
    output=root/"live"
    output.mkdir()
    for role,side,seed,width in [("parent",3,623017,840),("candidate",3,623017,840),
                                ("candidate",4,481279,800),("parent",4,481279,800)]:
        await game(root,output,role,side,seed,width)


if __name__=="__main__":
    if sys.argv[1:2]==["--actor"]:
        actor(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        asyncio.run(main(Path(sys.argv[1])))
