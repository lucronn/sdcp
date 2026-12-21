"""Match the full camera timelines to the gateway turns and sample the encoded game pictures."""
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

from score import CASES, HERE, read, unpack


def verify_movie(case, name):
    movie = HERE/(name+'.mp4')
    info = json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                      '-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_frames','-of','json',str(movie)]))
    stream, = info['streams']
    assert stream['codec_name']=='h264' and (stream['width'],stream['height'])==(960,600)
    assert Fraction(stream['avg_frame_rate'])==5
    with TemporaryDirectory() as tmp:
        unpack(CASES[case][0], Path(tmp))
        rows=list(map(json.loads,(Path(tmp)/'turns.jsonl').read_text().splitlines()))
    timeline=list(map(json.loads,(HERE/(name+'.jsonl')).read_text().splitlines()))
    assert int(stream['nb_frames']) == len(rows) == len(timeline)
    assert timeline==[[r['frame'],r['seconds']] for r in rows]
    photos=read(HERE/'pictures.json')[case]
    with tarfile.open(HERE/'pictures.tar.xz') as archive:
        for number in (2368,2376,2408):
            digest = photos[str(number)]['sha256']
            jpeg = archive.extractfile(digest+'.jpg').read()
            assert sha256(jpeg).hexdigest()==rows[number//4-1]['image_sha256']
            with Image.open(BytesIO(jpeg)) as original:
                reference = original.convert('RGB').resize((960,600),Image.Resampling.BICUBIC)
            seconds = (number//4-1)/5
            raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(seconds),'-i',str(movie),'-frames:v','1',
                                         '-f','rawvideo','-pix_fmt','rgb24','-'])
            decoded=Image.frombytes('RGB',reference.size,raw)
            error=max(ImageStat.Stat(ImageChops.difference(reference,decoded)).mean)
            assert error < 8, (case,number,error)
    print(name, len(rows), 'pictures at 5 fps, three sampled frames matched their original JPEGs')


if __name__=='__main__':
    verify_movie('candidate','full-trial')
    verify_movie('control_camera','selected-opening')
