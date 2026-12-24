"""Render the original game frames and the exact JPEG rectangles from the hop audit."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1280, 720
PAPER, INK, MUTED = '#f7f5ef', '#202a24', '#49594d'
GREEN, LINE, BOX = '#176747', '#b6c3b9', '#dfff65'
FONTS = Path(__file__).resolve().parents[5] / 'site/fonts'


def render(camera, trace, score, timing, output):
    packets = json.loads((camera / 'pictures.json').read_bytes())
    frames = {round(t * 20): k for packet in packets for t, k in packet['recent']}
    samples = {row['image']: row for row in trace['samples']}
    assert score['checks']['same_camera_and_controls']
    arrival, = score['players']['trial']['confirmed_landings']
    witness = arrival['occupied']
    assert frames[witness['frame']] == witness['jpeg'] and witness['bays'] == [5]
    assert trace['audit']['controls']['matching'] == score['players']['trial']['turns']

    @lru_cache(maxsize=45)
    def raster(key):
        jpeg = (camera/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        with Image.open(BytesIO(jpeg)) as im:
            im.draft('RGB', (im.width//2, im.height//2))
            return im.convert('RGB')

    @lru_cache(maxsize=30)
    def font(size, bold):
        return ImageFont.truetype(str(FONTS/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')), size)

    def words(draw, x, y, string, size, color=INK, bold=False):
        draw.text((x,y),string,font=font(size,bold),fill=color,anchor='lt')

    # Display the last three measured hops, followed by the recorded landing.
    observed=[f for f,k in sorted(frames.items()) if k in samples]
    last=observed[-1]
    start=last-110
    wide, tall=644,532
    def scene(frame, ending=False):
        key=frames[frame]
        field=raster(key)
        assert field.size==(460,380)
        canvas=Image.new('RGB',(WIDTH,HEIGHT),PAPER)
        d=ImageDraw.Draw(canvas)
        words(d,44,26,'SDCP    /    CONTEST PLAYER',18,GREEN,True)
        words(d,42,59,'How much of a frog do you need to read?',47,INK,True)
        x0,y0=44,139
        canvas.paste(field.resize((wide,tall),Image.Resampling.BILINEAR),(x0,y0))
        if key in samples and not ending:
            x,y,r,b=samples[key]['box']
            d.rectangle((x0+round(x*1.4),y0+round(y*1.4),x0+round(r*1.4)-1,y0+round(b*1.4)-1),outline=BOX,width=4)
        words(d,45,687,f'Original game camera   ·   {frame/20:.2f} s',18,MUTED)
        left=729
        if ending:
            words(d,left,159,'Same crossing, less CPU',36,INK,True)
            words(d,left,236,'Bay 5 at 44.15 s',32,GREEN,True)
            words(d,left,285,'Both notebooks made the same',25)
            words(d,left,320,'224 moves on this course.',25)
            d.line((left,386,1234,386),fill=LINE,width=2)
            words(d,left,418,'Across three recorded courses',24,MUTED)
            words(d,left,470,f'{100*timing["cpu_reduction"]:.1f}% less decision CPU',36,INK,True)
            words(d,left,536,f'{timing["controls"]:,} identical choices on the Mac.',25)
            words(d,left,595,'Same recorded game inputs.',21,MUTED)
        else:
            f=max(i for i in observed if i<=frame)
            sample=samples[frames[f]]
            xy=sample['box']
            cut=raster(frames[f]).crop(xy)
            assert sha256(cut.tobytes()).hexdigest()==sample['rgb_sha256']
            words(d,left,146,'Most recent hop check',32,INK,True)
            words(d,left,199,f'{f/20:.2f} s   ·   {cut.width} × {cut.height} pixels',23,MUTED)
            scale=4
            img=cut.resize((cut.width*scale,cut.height*scale),Image.Resampling.NEAREST)
            ix,iy=left,253
            d.rectangle((ix-2,iy-2,ix+img.width+1,iy+img.height+1),outline=GREEN,width=2)
            canvas.paste(img,(ix,iy))
            words(d,ix+img.width+30,268,'Previous reader',23,MUTED)
            words(d,ix+img.width+30,307,f'{field.width*field.height:,} pixels',32,INK,True)
            words(d,ix+img.width+30,369,'SDCP hop check',23,GREEN)
            words(d,ix+img.width+30,408,f'{cut.width*cut.height:,} pixels',32,INK,True)
            d.line((left,501,1234,501),fill=LINE,width=2)
            description={'native':'Read this JPEG rectangle.','reuse':'Reuse these already decoded pixels.','full':'Read the whole picture as a fallback.'}
            words(d,left,535,description[sample['method']],25,INK,True)
            words(d,left,587,'Every RGB value matches the same',23,MUTED)
            words(d,left,621,'patch in the full picture.',23,MUTED)
        return canvas

    output.parent.mkdir(parents=True,exist_ok=True)
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720',
         '-framerate','20','-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        def write(image, repeat=1):
            pixels=image.tobytes()
            for _ in range(repeat):
                ff.stdin.write(pixels)
        write(scene(start),24)
        for f in range(start,last+1):
            write(scene(f))
        write(scene(last),36)
        for f in range(witness['frame']-32,witness['frame']):
            write(scene(f))
        write(scene(witness['frame'],True),104)
        ff.stdin.close()
        assert ff.wait()==0

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('camera','trace','score','timing','output'):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    render(args.camera,*[json.loads(v.read_bytes()) for v in (args.trace,args.score,args.timing)],args.output)
