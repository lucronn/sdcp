"""Compare both decoded video boards with all 4,800 original frames, in playback order."""
from hashlib import sha256
from io import BytesIO
import json
import subprocess
from PIL import Image,ImageChops,ImageStat
from archive import Film,HERE,load


def verify():
    meta=load(HERE/'full-replay.json')
    film_path=HERE.parents[1]/'media/racing-progress-full.mp4'
    assert set(meta['files'])=={'racing-progress-full.mp4','racing-progress-full.jpg'}
    for name,digest in meta['files'].items():
        assert sha256((film_path.parent/name).read_bytes()).hexdigest()==digest
    actual=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_chapters',
        '-count_frames','-show_entries','stream=nb_read_frames,avg_frame_rate,codec_name,width,height,duration:chapter=start_time,end_time:chapter_tags=title',
        '-of','json',str(film_path)]))
    s=actual['streams'][0];chapters=actual['chapters']
    assert (s['width'],s['height'],s['avg_frame_rate'],s['nb_read_frames'],float(s['duration']))==(1200,800,'20/1','2640',132)
    assert s['codec_name']=='h264' and [float(c['start_time']) for c in chapters]==[0,5,10.95,28.65,65,125]
    assert float(chapters[-1]['end_time'])==132 and len(chapters)==6
    for a,b in zip(chapters,meta['probe']['chapters'],strict=True):
        assert (a['tags']['title'],float(a['start_time']),float(a['end_time']))==(b['tags']['title'],float(b['start_time']),float(b['end_time']))
    keys=['a/forward','a/guard','b/forward','b/guard']
    assert meta['source_order']==keys and meta['original_picture_count']==4800
    sources=[Film(HERE/'races'/key) for key in keys]
    assert all(sha256(f.raw).hexdigest()==meta['raw_sha256'][key] for key,f in zip(keys,sources))
    for q in meta['samples']:
        offset=0 if q['course']=='a' else 2
        assert q['video_frame']==100+(offset//2)*1200+q['frame']-1
        assert q['hashes']==[f.digest(q['frame']) for f in sources[offset:offset+2]]
    filters=('[0:v]trim=start_frame=100:end_frame=2500,split=2[l][r];'
             '[l]crop=484:484:32:134,scale=64:64:flags=area[left];'
             '[r]crop=484:484:638:134,scale=64:64:flags=area[right];[left][right]hstack,format=rgb24[out]')
    encoded=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(film_path),'-filter_complex',filters,
                                      '-map','[out]','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'])
    cache={}
    width=128;height=64;size=width*height*3
    assert len(encoded)==size*2400
    worst=0;sum_error=0
    for i in range(2400):
        frame=1+i%1200
        pair=Image.frombytes('RGB',(width,height),encoded[i*size:(i+1)*size])
        for lane in (0,1):
            film=sources[(i//1200)*2+lane]
            digest=film.digest(frame)
            if digest not in cache:
                with Image.open(BytesIO(film.jpeg(frame))) as im:
                    crop=im.crop((60,60,580,580)).resize((484,484),Image.Resampling.LANCZOS)
                    cache[digest]=crop.resize((64,64),Image.Resampling.BOX)
            data=pair.crop((lane*64,0,(lane+1)*64,64))
            error=sum(ImageStat.Stat(ImageChops.difference(data,cache[digest])).mean)/3
            assert error<5,(keys[(i//1200)*2+lane],frame,error)
            sum_error+=error;worst=max(worst,error)
    assert sum_error/4800<3
    return dict(source_boards=4800,video_frames=2640,seconds=132,average_rgb_error_255=round(sum_error/4800,3),
                maximum_frame_average_error_255=round(worst,3),chapters=6)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
