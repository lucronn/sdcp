"""Put the same seconds of the two November games beside each other at their original speed."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

from verify import base_for, read, reassemble, write

SIZE = (1024, 486)
PANELS = ((16, 54, 496, 454), (528, 54, 1008, 454))


def render_or_check(study, repo, *, render, locate_base=base_for):
    fonts = repo/"site/fonts"
    label = ImageFont.truetype(str(fonts/"barlow-semibold.ttf"), 26)
    small = ImageFont.truetype(str(fonts/"dm-sans-bold.ttf"), 16)
    times, feeds = [], []
    with TemporaryDirectory() as temp:
        for name in ("parent-known","trial-known"):
            full = Path(temp)/(name+".tar")
            folder = study/name
            _,packets = reassemble(folder,locate_base(name,study,repo),full)
            clock = {round(20*t):k for packet in packets for t,k in packet["recent"]}
            with tarfile.open(full) as archive:
                jpegs = {Path(m.name).stem:archive.extractfile(m).read() for m in archive
                         if m.isfile() and m.name.startswith("pictures/")}
            feeds.append((clock,jpegs))
            times.append([m["both_vacant"] for m in read(folder/"pairs.json")["matches"]])
    assert times[0] and times[1]
    start = max(1, times[0][-1] - 50)
    end = min(min(max(clock) for clock,_ in feeds), max(start+120, times[1][-1]+32))
    movie = study/"same-shuffle.mp4"
    output = None
    if render:
        output = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
            "-s","1024x486","-r","20","-i","-","-an","-c:v","libx264","-preset","fast","-crf","18",
            "-pix_fmt","yuv420p","-movflags","+faststart",str(movie)],stdin=subprocess.PIPE)
    else:
        result = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
            "-show_entries","stream=width,height,nb_frames,avg_frame_rate","-of","json",str(movie)]))
        stream, = result["streams"]
        assert (stream["width"],stream["height"],stream["avg_frame_rate"],int(stream["nb_frames"])) == (*SIZE,"20/1",end-start+1)
    checkpoints = {start,end} | {k for series in times for k in series if start <= k <= end}
    last = [None,None]
    panels = [None,None]
    for tick in range(start,end+1):
        if not render and tick not in checkpoints:
            continue
        canvas = Image.new("RGB",SIZE,"#f4f1ea")
        draw = ImageDraw.Draw(canvas)
        for i,((clock,jpegs),(x,y,right,bottom),title) in enumerate(zip(feeds,PANELS,("Previous player","Revised player"))):
            key = clock[tick]
            if key != last[i]:
                with Image.open(BytesIO(jpegs[key])) as img:
                    panels[i] = img.convert("RGB").resize((right-x,bottom-y),Image.Resampling.LANCZOS)
                last[i] = key
            canvas.paste(panels[i],(x,y))
            draw.text((x,11),title,font=label,fill="#1d2931")
            draw.text((right,22),f"{sum(m<=tick for m in times[i])} / 5 pairs",font=small,fill="#166355",anchor="rm")
        draw.text((16,460),f"Game clock   {tick/20:.2f} s",font=small,fill="#33424c")
        if render:
            output.stdin.write(canvas.tobytes())
        else:
            data = subprocess.check_output(["ffmpeg","-v","error","-i",str(movie),"-vf",f"select=eq(n\\,{tick-start})",
                    "-frames:v","1","-f","image2pipe","-vcodec","png","-"])
            actual = Image.open(BytesIO(data)).convert("RGB")
            for panel in PANELS:
                err = ImageStat.Stat(ImageChops.difference(actual.crop(panel),canvas.crop(panel))).mean
                assert max(err)<7, (tick,err)
    if render:
        output.stdin.close()
        if output.wait():
            raise RuntimeError("Could not encode the comparison")
    report = dict(first_game_s=start/20,last_game_s=end/20,frames=end-start+1,duration_s=(end-start+1)/20,
                  compared_game_frames=sorted(checkpoints))
    if render:
        write(study/"comparison.json",report)
    else:
        assert report==read(study/"comparison.json")
    print(report)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study",type=Path)
    cli.add_argument("repo",type=Path)
    cli.add_argument("--render",action="store_true")
    args=cli.parse_args()
    render_or_check(args.study.resolve(),args.repo.resolve(),render=args.render)
