"""Show the original December wall edge during the two walking measurements."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from walking_scale import measure

HERE = Path(__file__).resolve().parent


def render(old_game, new_game, start_old, start_new, output):
    earlier, later = measure(old_game,start_old), measure(new_game,start_new)
    spans = [x["observations"][-1]["native_heights"][3] - x["observations"][0]["native_heights"][3] for x in (earlier,later)]
    assert earlier["held_frames"] < later["held_frames"] and spans == [1,5]
    def font(size):
        return ImageFont.truetype(str(HERE.parents[1] / "site/fonts/dm-sans.ttf"),size)
    big, text, note = [font(size) for size in (39, 25, 20)]
    def panel(game, row):
        path=game/"pictures"/(row["jpeg"]+".jpg")
        if not path.exists():path=game/"opening"/f'{row["frame"]:05d}.jpg'
        data=path.read_bytes()
        assert sha256(data).hexdigest()==row["jpeg"]
        with Image.open(BytesIO(data)) as im:
            return (im.crop((200,145,800,605)).resize((502,385),Image.Resampling.LANCZOS),
                    im.crop((459,380,541,424)).resize((328,176),Image.Resampling.NEAREST))
    sequences=[[(row,panel(game,row)) for row in result["observations"]] for game,result in ((old_game,earlier),(new_game,later))]
    with subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1112x798","-r","12","-i","-","-an",
                           "-c:v","libx264","-threads","2","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",output],stdin=subprocess.PIPE) as enc:
        for frame in range(108):
            index=max(0,(frame-15)//8)
            canvas=Image.new("RGB",(1112,798),"#14272A");draw=ImageDraw.Draw(canvas)
            draw.text((30,14),"How far did the player walk?",font=big,fill="#FAFAEE")
            draw.text((31,66),"December maze  ·  Seven original center columns  ·  Enlarged edge below",font=note,fill="#BBD2CD")
            for side,(series,title) in enumerate(zip(sequences,("Earlier build","Revised build"))):
                row,(view,detail)=series[min(index,len(series)-1)]
                x=31+side*549
                draw.text((x,112),title,font=text,fill="#FAFAEE")
                draw.text((x+502,118),f'{row["acknowledged_frames"]} movement frames',font=note,fill="#BBD2CD",anchor="ra")
                canvas.paste(view,(x,155))
                draw.rectangle((x+216,351,x+286,389),outline="#B8F3CA",width=2)
                canvas.paste(detail,(x,562))
                height=row["native_heights"][3]
                draw.text((x+347,592),f"{height} px",font=big,fill="#B8F3CA")
                draw.text((x+347,644),"wall height",font=note,fill="#FAFAEE")
            draw.text((31,753),"The first measurement ended after one pixel of growth. The second waited for five.",font=note,fill="#FAFAEE")
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("old_game","new_game"):cli.add_argument(key,type=Path)
    for key in ("old_start","new_start"):cli.add_argument(key,type=float)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    render(args.old_game,args.new_game,args.old_start,args.new_start,args.output)
