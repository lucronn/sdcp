"""Render a paired construction order from the two games that satisfy the timing comparison."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from film import font, BG, PAPER, INK, MUTED
from replay import original


def clips(game, order, begin, end):
    ledger={r["frame"]:r for r in map(json.loads,(game/"turns.jsonl").read_text().splitlines())}
    cameras=json.loads((game/"pictures.json").read_bytes())
    clock={round(t*20):digest for r in cameras if begin<=r["frame"]<=end for t,digest in r["recent"]}
    assert all(n in clock for n in range(begin-2,end+1))
    return clock, ledger


def render(games, scorefile, source, output):
    sys.path.insert(0,str(source))
    from cave_practice import read_scene,cave_number
    card=json.loads(scorefile.read_bytes())
    reached=next(p for p in card["disputed_orders"] if p["meets_registered_time_test"])
    start=reached["order_frame"]
    episodes=[]
    for role,title in (("parent","Stone counter"),("trial","Stone counter + building label")):
        order=next(o for o in card[role]["orders"] if o["frame"]==start)
        episodes.append((role,title,order))
    end=episodes[0][2]["next_move"]["frame"]
    assert 0 < end-start <=32 and episodes[1][2]["next_move"]["frame"]<end
    sources=[clips(games/role,o,start,end) for role,_,o in episodes]
    fps=24
    encode=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
            "-r",str(fps),"-i","-","-an","-c:v","libx264","-threads","2","-preset","veryfast",
            "-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    output.parent.mkdir(parents=True,exist_ok=True)
    frames=[]
    with subprocess.Popen(encode,stdin=subprocess.PIPE) as encoder:
        for frame in range(start-2,end+1):
            canvas=Image.new("RGB",(1280,720),BG)
            draw=ImageDraw.Draw(canvas)
            draw.text((38,18),"When can the miner move on?",font=font(39,True),fill=INK)
            draw.text((40,75),"Same map. Both order the same five-stone smelter.",font=font(22),fill=MUTED)
            entries=[]
            for index,((role,title,order),(clock,turns)) in enumerate(zip(episodes,sources,strict=True)):
                left=35+index*612
                draw.rounded_rectangle((left,126,left+594,668),radius=12,fill=PAPER)
                draw.text((left+14,139),title,font=font(22,True),fill=INK)
                key=clock[frame]
                data=original(games/role,key)
                with Image.open(BytesIO(data)) as source_image:
                    photo=source_image.convert("RGB")
                canvas.paste(photo.resize((566,318),Image.Resampling.LANCZOS),(left+14,180))
                scene,_,hud=read_scene(data)
                assert scene=="battle"
                stone=cave_number(hud,749)
                draw.text((left+15,515),f"Stone   {order['stone']} → {stone if stone is not None else '—'}",font=font(22),fill=MUTED)
                next_move=order["next_move"]
                if frame < start:
                    label="Offer on screen"
                elif frame>=next_move["frame"]:
                    label=f"Next command at +{(next_move['frame']-start)/20:.2f} s"
                elif frame>=order["heading_decision"]["frame"]:
                    label="Heading seen. Waiting."
                else:
                    label="Build command issued"
                draw.text((left+14,557),label,font=font(26,True),fill=INK)
                latest=turns[4*(frame//4)]
                tool=latest["tool"]
                draw.text((left+15,611),f"Latest reply   {tool}",font=font(18),fill=MUTED)
                entries.append({"photo":key,"stone":stone,"latest_reply":tool})
            draw.text((38,681),f"Game time  {frame/20:.2f} s     ·     Original frames, slowed 5× and held at the ends",
                      font=font(16),fill=MUTED)
            repetitions=6 + (14 if frame==start-2 else 50 if frame==end else 0)
            pixels=canvas.tobytes()
            for _ in range(repetitions):encoder.stdin.write(pixels)
            frames.append({"frame":frame,"repeat":repetitions,"pictures":entries})
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError("Could not encode the comparison")
    return {"input":scorefile.name,"order":start,"next_actions":{r:v["next_move"] for r,_,v in episodes},
            "fps":fps,"encoded_frames":sum(f["repeat"] for f in frames),"frames":frames,
            "sha256":sha256(output.read_bytes()).hexdigest()}


if __name__=="__main__":
    print(json.dumps(render(*(Path(s).resolve() for s in sys.argv[1:])),indent=2))
