"""Render both matched one-minute games from their original camera samples at real speed."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from subprocess import PIPE, Popen
import importlib.util

from PIL import Image, ImageDraw, ImageOps

from score import HERE, read, report

PARENT = Path(__file__).resolve().parents[1] / 'film.py'
spec = importlib.util.spec_from_file_location('first_round_camera', PARENT)
camera = importlib.util.module_from_spec(spec)
spec.loader.exec_module(camera)


@lru_cache(maxsize=64)
def photo(path):
    with Image.open(path) as original:
        return ImageOps.contain(original.convert('RGB'), (580, 498), Image.Resampling.LANCZOS)


def film(root, dest, study=HERE):
    cases=report(root,study)['cases']
    layouts=read(study/'cases.json')['cases']
    title,label,body=camera.font(33,True),camera.font(22,True),camera.font(19)
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','10',
         '-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-preset','fast',
         '-movflags','+faststart',str(dest)]
    with Popen(cmd, stdin=PIPE) as enc:
        for name,layout in layouts.items():
            w,h=layout['viewport']
            size=f'{w} × {h}'
            sides=[name+'-release',name+'-trial']
            cameras=[camera.samples(root/side) for side in sides]
            last_frame=cases[sides[0]]['frames_drawn']-4
            for tick in range(2,last_frame+1,2):
                now=tick/20
                image=Image.new('RGB',(1280,720),'#111c23')
                draw=ImageDraw.Draw(image)
                draw.text((32,18),'What happens after the first round?',font=title,fill='#eef4f5')
                draw.text((33,65),f'Same game and opponent   /   {size}   /   {now:.1f} game seconds',font=body,fill='#b7cbd0')
                for j,(side,samples) in enumerate(zip(sides,cameras,strict=True)):
                    x=32+620*j
                    draw.text((x,104),['Released notebook','Candidate'][j],font=label,fill=('#c1cbd0','#69ddd0')[j])
                    frame=photo(samples[tick])
                    image.paste(frame,(x+(592-frame.width)//2,142+(498-frame.height)//2))
                    panels=[r for r in cases[side]['results'] if r['first']<=now]
                    won,drawn,lost=panels[-1]['score'] if panels else [0,0,0]
                    draw.text((x+4,661),f'{won} won     {drawn} drawn     {lost} lost',font=label,fill='#e6eef0')
                draw.line((640,105,640,689),fill='#3c5059')
                enc.stdin.write(image.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Video encoding failed')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    args=cli.parse_args()
    film(args.originals,args.output,args.study)
