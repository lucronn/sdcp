"""Play the two first A cameras at 20 Hz, then hold the confirmed landing picture."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'four-color-memory'))
from film import font


def camera(root):
    packets = json.loads((root / 'pictures.json').read_bytes())
    return {round(t*20):root / 'pictures' / (key+'.jpg') for p in packets for t,key in p['recent']}


def render(release, trial, score, output):
    targets = json.loads(score.read_bytes())['crossings']
    last = targets[0]['frame']
    cameras = [camera(release),camera(trial)]
    width, height = 1120, 680
    title, label, small = font(33, True), font(25, True), font(20)
    args = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
            '-s',f'{width}x{height}','-r','20','-i','-','-an','-c:v','libx264','-threads','1',
            '-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as ff:
        for tick in range(1,last+51):
            frame = min(last,tick)
            image = Image.new('RGB',(width,height),'#101a20')
            draw = ImageDraw.Draw(image)
            draw.text((32,16),'Crossing a road and a river from game pictures',font=title,fill='#f2f4ee')
            draw.text((32,66),'Released player',font=label,fill='#c3d1cf')
            draw.text((576,66),'Reads the moving lanes',font=label,fill='#77e0c4')
            for x,stream in zip((32,576),cameras,strict=True):
                with Image.open(stream[frame]) as photo:
                    image.paste(photo.convert('RGB').crop((0,0,500,500)),(x,111))
            note = 'Far bank reached' if tick >= last else 'Follow the green square'
            if tick > last:
                note += '  ·  landing frame held'
            draw.text((32,630),f'{frame/20:.2f} game seconds',font=small,fill='#ccd8db')
            draw.text((576,630),note,font=small,fill='#eef3f1')
            ff.stdin.write(image.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError('Video encoder failed')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('release','trial','score','output'):
        cli.add_argument(name,type=Path)
    render(**vars(cli.parse_args()))
