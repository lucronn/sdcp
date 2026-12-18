"""Compare all three boards with all 7,200 original game pictures in order."""
from hashlib import sha256
from io import BytesIO
import json
import subprocess
from PIL import Image,ImageChops,ImageStat
from archive_check import Film,HERE,load


def check():
    meta=load(HERE/'film.json')
    media=HERE.parents[1]/'media'
    target=media/'restarting-a-race.mp4'
    assert set(meta['files'])=={'restarting-a-race.mp4','restarting-a-race.jpg'}
    assert all(sha256((media/name).read_bytes()).hexdigest()==v for name,v in meta['files'].items())
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries',
                    'stream=width,height,codec_name,avg_frame_rate,nb_read_frames,duration','-of','json',str(target)]))['streams'][0]
    assert (probe['width'],probe['height'],probe['codec_name'],probe['avg_frame_rate'],int(probe['nb_read_frames']),
            float(probe['duration']))==(1280,678,'h264','20/1',2520,126)
    positions=meta['board_x']
    assert (positions,meta['side'],meta['board_y'],meta['original_frame_count'])==([25,448,871],384,121,7200)
    filters=['[0:v]trim=end_frame=2400,format=rgb24,split=3[a][b][c]']
    for k,x in zip('abc',positions):
        filters.append(f'[{k}]crop=384:384:{x}:121,scale=64:64:flags=area[{k}2]')
    filters.append('[a2][b2][c2]hstack=inputs=3,format=rgb24[out]')
    proc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',str(target),'-filter_complex',';'.join(filters),
                           '-map','[out]','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    errors=[]
    try:
        for c in ('a','b'):
            films=[]
            for p in ('guard','local','offline'):
                key=c+'/'+p
                film=Film(HERE/'races'/key)
                assert sha256(film.raw).hexdigest()==meta['source_hashes'][key]
                films.append(film)
            cache={}
            for n in range(1,1201):
                boards=Image.frombytes('RGB',(192,64),proc.stdout.read(192*64*3))
                for i,film in enumerate(films):
                    h=film.digest(n)
                    if h not in cache:
                        with Image.open(BytesIO(film.jpeg(n))) as src:
                            src=src.crop((60,60,580,580)).resize((384,384),Image.Resampling.LANCZOS)
                            cache[h]=src.resize((64,64),Image.Resampling.BOX)
                    board=boards.crop((i*64,0,(i+1)*64,64))
                    e=sum(ImageStat.Stat(ImageChops.difference(board,cache[h])).mean)/3
                    assert e<5,(c,n,i,e)
                    errors.append(e)
        assert not proc.stdout.read(1)
    finally:
        proc.stdout.close()
        if proc.wait()!=0:
            raise RuntimeError('Could not decode the race replay')
    assert len(errors)==7200 and sum(errors)/len(errors)<3
    return dict(boards=len(errors),seconds=126,mean_rgb_error=round(sum(errors)/len(errors),3),max_rgb_error=round(max(errors),3))

if __name__=='__main__':
    print(json.dumps(check(),indent=2))
