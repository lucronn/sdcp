"""Show a photographed crossing whose start and end selections have identical pixels."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from desktop_watch import history


def render(camera, measurements, out):
    rows = json.loads(measurements.read_bytes())["selections"]
    crossing = max((r for r in rows if r["status"] == "returned" and r["endpoints_equal"]),
                   key=lambda row: row["away_ms"])
    times = history(camera)
    def picture(frame):
        data = (camera/"pictures"/(times[frame]+".jpg")).read_bytes()
        assert sha256(data).hexdigest() == times[frame]
        with Image.open(BytesIO(data)) as source:
            return source.convert("RGB")

    x,y,w,h = crossing["bounds"]
    box = (x,y,x+w,y+h)
    first, last = crossing["first"], crossing["last"]
    original = picture(first).crop(box)
    assert original.tobytes() == picture(last).crop(box).tobytes()
    # Among frames with equal strong contrast, use the one nearest the interval midpoint.
    def contrasting_pixels(frame):
        from PIL import ImageChops
        diff = ImageChops.difference(original,picture(frame).crop(box)).convert("L")
        return sum(diff.histogram()[51:])
    midpoint = (crossing["changed"] + crossing["returned"]) / 2
    middle = max(range(crossing["changed"],crossing["returned"]),
                 key=lambda tick: (contrasting_pixels(tick), -abs(tick - midpoint)))
    fontdir = Path(__file__).resolve().parents[5]/"site/fonts"
    regular = lambda size: ImageFont.truetype(str(fontdir/"dm-sans.ttf"),size)
    bold = lambda size: ImageFont.truetype(str(fontdir/"dm-sans-bold.ttf"),size)
    canvas = Image.new("RGB",(1120,558),"#f4f3ec")
    d = ImageDraw.Draw(canvas)
    ink,green,pale = "#19352c","#146750","#9caea0"
    d.text((30,19),"Two screenshots missed the crossing.",font=bold(37),fill=ink)
    d.text((32,74),"Same patch of the same court, two seconds apart.",font=regular(22),fill=ink)
    preview = picture(middle).resize((474,336),Image.Resampling.LANCZOS)
    canvas.paste(preview,(32,149))
    d.rectangle((31,148,506,485),outline=pale)
    sx, sy = 474 / picture(middle).width, 336 / picture(middle).height
    d.rectangle((32+x*sx,149+y*sy,32+(x+w)*sx,149+(y+h)*sy),outline=green,width=3)
    d.text((32,116),"Original practice camera",font=bold(18),fill=ink)
    d.text((540,126),"Selected pixels, enlarged",font=bold(21),fill=ink)
    for x0,(caption,tick) in zip((540,729,918),(("First",first),("During",middle),("Last",last)),strict=True):
        crop = picture(tick).crop(box).resize((166,157),Image.Resampling.NEAREST)
        canvas.paste(crop,(x0,193))
        d.rectangle((x0-1,192,x0+166,350),outline=pale)
        d.text((x0,159),caption,font=bold(19),fill=ink)
        d.text((x0,362),f"{tick/20:.2f} s",font=regular(19),fill=ink)
    d.text((540,421),f"Changed at {crossing['changed']/20:.2f} s. Back at {crossing['returned']/20:.2f} s.",font=bold(22),fill=green)
    d.text((540,460),"First and last match, pixel for pixel.",font=regular(21),fill=ink)
    d.text((32,514),f"The pixels differed for {crossing['away_ms']:g} ms. SDCP returned the times and zero images.",font=bold(22),fill=ink)
    canvas.save(out)


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    for arg in ("camera","measurements","output"):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    render(a.camera,a.measurements,a.output)
