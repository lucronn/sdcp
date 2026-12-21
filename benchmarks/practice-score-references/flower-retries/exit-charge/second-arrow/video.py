"""Compare selected frames from both public movies with the original gateway JPEGs."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageStat
from verify import HERE, unpack


def geometry(movie):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                    'stream=width,height,nb_frames,avg_frame_rate','-of','json',str(movie)]))
    stream,=info['streams']
    return (stream['width'],stream['height'],int(stream['nb_frames']),stream['avg_frame_rate'])


def picture(movie, seconds, size):
    raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(seconds),'-i',str(movie),
                                 '-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    return Image.frombytes('RGB',size,raw)


def close(original, actual):
    error=ImageStat.Stat(ImageChops.difference(original,actual)).mean
    assert max(error)<8, error


def verify():
    full=HERE/'full-december.mp4'
    film=HERE/'the-second-arrow.mp4'
    assert geometry(full)==(960,600,2999,'5/1')
    assert geometry(film)==(1280,720,240,'10/1')
    times=list(map(json.loads,(HERE/'full-december.jsonl').read_text().splitlines()))
    assert times==[[f,f/20] for f in range(4,12000,4)]
    with TemporaryDirectory() as folder:
        root=Path(folder)
        unpack(HERE/'corridor-pictures.tar.xz',root)
        for frame in (2828,2840,2852):
            with Image.open(root/'trial'/f'{frame:05d}.jpg') as image:
                original=image.convert('RGB').resize((960,600),Image.Resampling.BICUBIC)
            close(original,picture(full,(frame//4-1)/5,original.size))
        # At twelve seconds the two panels show the players' first different positions.
        shot=picture(film,12,(1280,720))
        for role,x in [('selected',40),('trial',660)]:
            with Image.open(root/role/'02840.jpg') as im:
                w,h=im.size
                tile=min(w/30,h/22)
                left,top=(w-30*tile)/2,(h-20*tile)/2
                crop=tuple(round(v) for v in (left+5.5*tile,top+13.5*tile,left+15.5*tile,top+19.5*tile))
                im=im.convert('RGB').crop(crop).resize((580,348),Image.Resampling.LANCZOS)
                close(im.crop((3,3,577,345)),shot.crop((x+3,217,x+577,559)))
    print('Verified both 720p comparison panels, three original game frames and the complete 2,999-frame camera clock.')


if __name__=='__main__':
    verify()
