"""Show the original camera beside the exact rows used during the 17-pad round."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

from replay import HERE, one

FONT = HERE.parents[2] / "site/fonts"


@lru_cache(maxsize=16)
def font(size, bold=False):
    return ImageFont.truetype(str(FONT / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def render(source, kit, episode, destination):
    sys.path[:0] = [str(source), str(kit)]
    from flash_sequence import AddedLightSequence, pad_row_plan
    from jpeg_rows import read_bands
    sample = AddedLightSequence.sample
    observed = {}
    first, end = 2000, 2260

    def trace(reader, jpeg):
        same = jpeg == reader.last_jpeg
        values = sample(reader, jpeg)
        if first <= reader.last_frame < end:
            assert values and not reader.needs_board_check(values)
            observed[reader.last_frame] = (sha256(jpeg).hexdigest(),reader.viewport,reader.size,reader.pads,values,same)
        return values

    with patch.object(AddedLightSequence, "sample", trace):
        one(source, kit, episode, "trial", False)
    assert set(observed) == set(range(first,end))
    destination.parent.mkdir(parents=True, exist_ok=True)

    @lru_cache(maxsize=40)
    def panels(key, viewport, size, pads):
        jpeg = (episode/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        reduction, draft, intervals = pad_row_plan(viewport, size, pads)
        bands = read_bands(jpeg,*viewport,reduction,intervals)
        sparse = Image.new("RGB",draft,"#d6d9d3")
        offset = 0
        for top,bottom in intervals:
            count = bottom-top
            sparse.paste(bands.crop((0,offset,draft[0],offset+count)),(0,top))
            offset += count
        with Image.open(BytesIO(jpeg)) as im:
            im.draft("RGB",(100,100))
            assert im.size == draft
            return im.resize((525,342),Image.Resampling.NEAREST),sparse.resize((525,342),Image.Resampling.NEAREST),draft[1],offset

    @lru_cache(maxsize=64)
    def frame(key, viewport, size, pads, values, same, second):
        left, right, total, returned = panels(key,viewport,size,pads)
        image = Image.new("RGB",(1136,610),"#f7f3eb")
        draw = ImageDraw.Draw(image)
        draw.text((25,15),"How much of this picture does the player need?",font=font(35,True),fill="#132c32")
        draw.text((27,71),f"Original Ubuntu camera   ·   Hard mode   ·   {second//60}:{second%60:02d}",font=font(21),fill="#536166")
        draw.text((27,115),f"Earlier reader   ·   {total} rows",font=font(24,True),fill="#132c32")
        draw.text((579,115),f"Revised reader   ·   {returned} rows",font=font(24,True),fill="#132c32")
        image.paste(left,(27,156))
        image.paste(right,(579,156))
        draw.text((27,520),"Same four sampled colors",font=font(22,True),fill="#163e36")
        for i,color in enumerate(values):
            x=308+i*40
            draw.rounded_rectangle((x,517,x+32,548),radius=5,fill=color,outline="#586769")
        caption = "Repeated picture. Both readers reuse the preceding measurement." if same else "Changed picture. The revised reader samples the two strips shown above."
        draw.text((27,563),caption,font=font(22),fill="#35484a")
        return image.tobytes()

    cmd = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-s","1136x610","-pix_fmt","rgb24","-r","20",
           "-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(destination)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for tick in range(first,end):
            proc.stdin.write(frame(*observed[tick],tick//20))
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode the recorded camera comparison")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","kit","episode","destination"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    render(args.source.resolve(),args.kit.resolve(),args.episode.resolve(),args.destination.resolve())
