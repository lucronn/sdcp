"""Verify the filmed controls, charges and room arrivals against original organizer pictures."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image,ImageChops,ImageStat
from measure import CASES,HERE,read,room,unpack,write


def witnesses(rows,attempts):
    frames={}
    for ordinal in (1,2):
        steps,exited=room(rows,attempts,ordinal,5)
        frames[f'visit_{ordinal}_entry']=steps[0]['row']['frame']
        for i,(a,b) in enumerate(zip(steps,steps[1:])):
            if a['state'][2]<b['state'][2]:
                frames[f'visit_{ordinal}_catch_after_move_{i+1}']=b['row']['frame']
        if exited:
            frames[f'visit_{ordinal}_upstairs']=exited['frame']
    floor_seven,_=room(rows,attempts,2,7)
    if floor_seven:
        frames['second_attempt_floor_seven']=floor_seven[0]['row']['frame']
    frames['first_different_key']=read(HERE/'crossing.json')['first_different_reply']['frame']
    return frames


def verify(source,pack):
    sys.path.insert(0,str(source.resolve()))
    from dungeon_movement import pictured_hud
    from agent import dungeon_scene

    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        unpack(CASES['crossing_trial'][0],root)
        rows=list(map(json.loads,(root/'turns.jsonl').read_text().splitlines()))
        attempts=read(root/'practice.json')['maze_attempts']
    with (HERE/'full-trial.jsonl').open() as log:
        assert list(map(json.loads,log))==[[r['frame'],r['seconds']] for r in rows]
    stream,=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                        '-show_entries','stream=nb_frames,width,height,avg_frame_rate,codec_name','-of','json',
                        str(HERE/'full-trial.mp4')]))['streams']
    assert (int(stream['nb_frames']),stream['width'],stream['height'],stream['avg_frame_rate'],stream['codec_name'])==(len(rows),960,600,'5/1','h264')
    frames=witnesses(rows,attempts)
    archive=HERE/'original-pictures.tar.xz'
    if pack:
        with tarfile.open(archive,'w:xz',preset=1) as photos:
            for frame in sorted(set(frames.values())):
                path=pack/f'{frame:05d}.jpg'
                photos.add(path,arcname=path.name,recursive=False)
    out={}
    with tarfile.open(archive) as photos:
        for label,frame in frames.items():
            jpeg=photos.extractfile(f'{frame:05d}.jpg').read()
            row=rows[frame//4-1]
            assert row['frame']==frame and sha256(jpeg).hexdigest()==row['image_sha256']
            hud=pictured_hud(jpeg)
            assert hud==row['hud']
            cells,_=dungeon_scene(jpeg)
            assert cells.index('@')==row['maze_tiles'].index('@')
            if label.endswith('entry') or label.endswith('upstairs') or label=='first_different_key':
                seconds=(frame//4-1)/5
                raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(seconds),'-i',str(HERE/'full-trial.mp4'),
                                             '-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
                with Image.open(BytesIO(jpeg)) as original:
                    reference=original.convert('RGB').resize((960,600),Image.Resampling.BICUBIC)
                sample=Image.frombytes('RGB',reference.size,raw)
                assert max(ImageStat.Stat(ImageChops.difference(reference,sample)).mean)<8
            out[label]=dict(frame=frame,seconds=row['seconds'],player=cells.index('@'),**hud,sha256=row['image_sha256'])
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--pack',type=Path,help='Original camera-pictures directory')
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    results=verify(args.source,args.pack)
    if args.write:
        write(HERE/'pictures.json',results)
    else:
        assert results==read(HERE/'pictures.json')
    print(len(results),'original camera readings verified')
