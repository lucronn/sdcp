"""Show the two actual Q windows side by side, aligned on the frame each notebook ordered Q."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

from replay import original

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
BG, PAPER, INK, MUTED = "#f0f2ee", "#ffffff", "#132524", "#3c5451"


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def photos(folder, card, frame, scanner):
    from agent import cave_image
    from heading import smelter_offer
    from cave_practice import read_scene, cave_number
    order, = [r for r in card["orders"] if r["frame"] == frame and r["eligible_smelter"]]
    pictures = json.loads((folder / "pictures.json").read_bytes())
    by_frame = {round(t*20): digest for r in pictures if frame<=r["frame"]<=frame+8
                for t, digest in r["recent"]}
    window = {}
    for rel in range(-2, 9):
        k = by_frame[frame+rel]
        data = original(folder, k)
        scene, _, hud = read_scene(data)
        resources = [cave_number(hud, x) for x in (123, 416, 749)]
        menu = cave_image(data, bands=True)
        point = tuple(order["point"])
        completed = scanner.visible(menu, point)
        offer = smelter_offer(menu, point, resources)
        assert scene == "battle"
        with Image.open(BytesIO(data)) as source:
            screen = source.convert("RGB")
        scale = screen.width / 960
        x,y = order["point"]
        box = (x-5,y+26,min(960,x+396),y+84)
        receipt = screen.crop(tuple(round(c*scale) for c in box))
        preview = screen.resize((566,318), Image.Resampling.LANCZOS)
        ImageDraw.Draw(preview).rectangle(tuple(round(c*566/960) for c in box), outline="#9ef1ce", width=2)
        window[rel] = dict(photo=k,stone=resources[-1],preview=preview,receipt=receipt,
                           full_health=completed, offer=offer)
    return order, window


def film(source, nov, aug, nov_card, aug_card, output):
    sys.path.insert(0,str(source))
    from heading import SmelterHeading
    scanner = SmelterHeading((HERE / 'calibration.jpg').read_bytes())
    episodes = []
    for folder, card_file, f in ((nov,nov_card,840),(aug,aug_card,8828)):
        card = json.loads(card_file.read_bytes())
        order, window = photos(folder,card,f,scanner)
        assert order["first_camera"] and order["first_camera"]["frame"] <= f+8
        assert f+next(rel for rel, picture in window.items() if picture["full_health"]) == order["first_camera"]["frame"]
        episodes.append((order,window))
    assert episodes[0][0]["exact_stone_payment"] and episodes[1][0]["exact_stone_payment"] is None
    assert [(w[0]["stone"], w[8]["stone"]) for _,w in episodes] == [(15,10),(58,54)]
    fps=24
    encode = ["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
              "-s","1280x720","-r",str(fps),"-i","-","-an","-c:v","libx264","-preset","veryfast",
              "-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    counts=[(-2,17),(-1,8),(0,44),*[(n,9) for n in range(1,8)],(8,77)]
    with subprocess.Popen(encode, stdin=subprocess.PIPE) as proc:
        for rel,repeat in counts:
            canvas=Image.new("RGB",(1280,720),BG)
            draw=ImageDraw.Draw(canvas)
            draw.text((38,21),"Did the smelter build?",font=font(39,True),fill=INK)
            draw.text((40,76),"Two live Cavebots games. Both smelters cost five stone.",font=font(22),fill=MUTED)
            for i, ((order,window),name) in enumerate(zip(episodes,("November","August"))):
                x=36+i*612
                draw.rounded_rectangle((x,130,x+594,678),radius=12,fill=PAPER)
                now=order["frame"]+rel
                draw.text((x+14,140),f"{name}   {now/20:.2f} s",font=font(23,True),fill=INK)
                status = "Q delivered" if now>=order["delivered_frame"] else "Q ordered" if rel>=0 else "Before Q"
                draw.text((x+578,146),status,font=font(17),fill=MUTED,anchor="rt")
                photo=window[rel]
                canvas.paste(photo["preview"],(x+14,181))
                crop=photo["receipt"]
                fit=crop.resize((566,round(crop.height*566/crop.width)),Image.Resampling.LANCZOS)
                canvas.paste(fit,(x+14,515))
                before=window[0]["stone"]
                draw.text((x+14,608),f"Stone   {before} → {photo['stone']}",font=font(24,True),fill=INK)
                state = "Smelter at full health" if photo["full_health"] else "Construction offer" if photo["offer"] else "No readable heading"
                draw.text((x+14,644),state,font=font(17),fill=MUTED)
            draw.text((40,686),"Original camera frames aligned on Q and slowed for reading.",font=font(15),fill=MUTED)
            pixels=canvas.tobytes()
            for _ in range(repeat):
                proc.stdin.write(pixels)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode the original game pictures")
    result={"fps":fps,"frames":sum(n for _,n in counts),"holds":[list(t) for t in counts],"games":[]}
    for order,window in episodes:
        result["games"].append({"order":order["frame"],"delivered":order["delivered_frame"],
            "first_full_health":order["first_camera"],"first_stone_change":order["first_stone_change"],
            "frames":{str(rel):{"photo":v["photo"],"stone":v["stone"],
                                 "full_health":v["full_health"],"offer":v["offer"]} for rel,v in window.items()}})
    return result


if __name__ == "__main__":
    print(json.dumps(film(*map(Path,sys.argv[1:])),indent=2))
