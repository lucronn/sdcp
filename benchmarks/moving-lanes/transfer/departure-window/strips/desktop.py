"""Apply the unchanged moving-strip reader to two archived Linux document lookups."""
from collections import Counter, deque
from hashlib import sha256
import gzip
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from measure import band, bits, tally
from reader import Strip, recover


def read_video(path):
    stream = json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=width,height,avg_frame_rate','-of','json',path]))['streams'][0]
    w,h = stream['width'],stream['height']
    if stream['avg_frame_rate'] != '8/1':
        raise ValueError('The registered recording cadence changed')
    size = h-2*(h//10)
    visible = (1<<size)-1
    columns = {round(w*i/10):deque(maxlen=4) for i in range(1,10)}
    command = ['ffmpeg','-v','error','-i',path,'-map','0:v:0','-f','rawvideo','-pix_fmt','gray','-']
    rows = []
    with subprocess.Popen(command,stdout=subprocess.PIPE) as process:
        tick = 0
        while data := process.stdout.read(w*h):
            if len(data) != w*h:
                raise ValueError('Incomplete video frame')
            gray = np.frombuffer(data,np.uint8).reshape(h,w)
            for x,history in columns.items():
                ink = np.median(gray[h//10:h-h//10,x-4:x+5],axis=1) < 112
                original = Strip(tick/8,size,bits(ink),visible)
                if tick >= 4 and tick%4 == 0:
                    for tenth in range(1,10):
                        top = round(size*tenth/10)-9
                        mask = band(top,18)
                        hidden = original.hide(mask)
                        fg,bg,shifts = recover(hidden,history,mask,48)
                        offsets = [dx for _,dx in shifts]
                        if sum(dx>0 for dx in offsets)>=2 and not any(dx<0 for dx in offsets):
                            direction = 1
                        elif sum(dx<0 for dx in offsets)>=2 and not any(dx>0 for dx in offsets):
                            direction = -1
                        else:
                            direction = 0
                        if direction:
                            condition = 'moving'
                            sources = {t for t,dx in shifts if dx*direction>0}
                            fg,bg,_ = recover(hidden,[s for s in history if s.seconds in sources],mask,48)
                        elif len(offsets)>=2 and all(dx==0 for dx in offsets):
                            condition = 'stationary'
                        else:
                            condition = 'undetermined'
                        rows.append(dict(frame=tick,x=x,y=h//10+top,condition=condition,
                                         actual=(original.marks & mask)>>top,foreground=fg>>top,
                                         background=bg>>top,offsets=offsets))
                history.append(original)
            tick+=1
        if process.wait():
            raise RuntimeError('FFmpeg could not decode the archived desktop')
    return rows


def summary(rows):
    result = {}
    mask = (1<<18)-1
    for group in ('all','moving','stationary','undetermined'):
        selected = rows if group=='all' else [r for r in rows if r['condition']==group]
        totals,mixed = Counter(), Counter()
        mixed_windows = 0
        for r in selected:
            counts = tally(r['actual'],mask,r['foreground'],r['background'])
            totals.update(counts)
            if 0<r['actual']<mask:
                mixed.update(counts)
                mixed_windows+=1
        known = sum(v for k,v in totals.items() if not k.startswith('unknown'))
        ink = totals['true_foreground']+totals['false_foreground']
        mixed_known = sum(v for k,v in mixed.items() if not k.startswith('unknown'))
        result[group] = dict(windows=len(selected),mixed_windows=mixed_windows,counts=totals,
                             mixed_counts=mixed,mixed_coverage=mixed_known/sum(mixed.values()) if mixed else 0,
                             accuracy=(totals['true_foreground']+totals['true_background'])/known if known else None,
                             false_ink_fraction=totals['false_foreground']/ink if ink else None)
    return result


def run(videos,output):
    data,files = {},{}
    for key in ('plain-text','large-print'):
        path = videos/('group-2-'+key+'-1.mp4')
        files[key] = dict(file=path.name,sha256=sha256(path.read_bytes()).hexdigest())
        data[key] = read_video(path)
    totals = summary([r for group in data.values() for r in group])
    moving = totals['moving']
    passed = (moving['mixed_windows']>=20 and moving['mixed_coverage']>=.5
              and moving['accuracy'] is not None and moving['accuracy']>=.995
              and moving['false_ink_fraction'] is not None and moving['false_ink_fraction']<=.001)
    archive = output.with_suffix('.windows.json.gz')
    archive.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
    report = dict(sources=files,per_recording={key:summary(rows) for key,rows in data.items()},
                  total=totals,passed=passed,window_records_sha256=sha256(archive.read_bytes()).hexdigest())
    output.write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    run(*(Path(value).resolve() for value in sys.argv[1:]))
