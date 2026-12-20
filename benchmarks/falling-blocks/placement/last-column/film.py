"""Render synchronized decision pictures around the first demonstrated overshoot."""
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from probe import content
from verify import HERE


def font(size, bold=False):
    for name in (('/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else '/System/Library/Fonts/Supplemental/Arial.ttf'),
                 ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')):
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            continue
    return ImageFont.load_default()


def render():
    result=json.loads((HERE/'results.json').read_bytes())
    host=next(h for h in ('mac','linux') if result['pairs'][h]['witnessed_prevented_overshoot'])
    fork=result['pairs'][host]['first_different_request']
    at=fork['frame']
    column=fork['installed']['target']
    sources=[]
    for role in ('installed','candidate'):
        files=content(HERE/(host+'-'+role+'.tar.xz'))
        packets=json.loads(files['pictures.json'])
        timeline={round(t*20):h for p in packets for t,h in p['recent']}
        turns={r['frame']:r for r in map(json.loads,files['turns.jsonl'].splitlines())}
        sources.append((files,timeline,turns))
    color='#eff3f2'
    labels={'ArrowRight':'Right','ArrowLeft':'Left','ArrowDown':'Down','ArrowUp':'Rotate'}
    top=font(26,True);text=font(19);small=font(17,True)
    landing=result['pairs'][host]['next_confirmed_landing']
    final=max(landing['installed_frame'],landing['candidate_frame'])+6 if landing else at+75
    ticks=list(range(at-26,at))+[at]*12
    for t in range(at+1,at+12):
        ticks.extend([t]*4)
    ticks.extend(range(at+12,final+1))
    if landing:
        ticks.extend([final]*24)
    outfile=HERE/'overshoot.mp4'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','744x650',
         '-r','16','-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-movflags','+faststart',str(outfile)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for tick in ticks:
            im=Image.new('RGB',(744,650),'#101b23')
            pen=ImageDraw.Draw(im)
            pen.text((22,13),'Stopping a falling piece on its chosen column',font=top,fill=color)
            pen.text((22,48),'Game clock   %.2f s' % (tick/20),font=text,fill='#a9c7ce')
            for i,(files,timeline,turns) in enumerate(sources):
                x=30+374*i
                pen.text((x,85),('Installed player','Wait one turn')[i],font=small,fill=color)
                jpeg=files['pictures/'+timeline[tick]+'.jpg']
                with Image.open(BytesIO(jpeg)) as pic:
                    w,h=pic.size
                    board=pic.crop(((w-320)//2,(h-640)//2,(w+320)//2,(h+640)//2))
                im.paste(board.resize((240,480),Image.Resampling.NEAREST),(x,124))
                # The target marks the chosen left edge of the four-square piece.
                if at-4<=tick<=at+8:
                    px=x+column*24
                    pen.polygon([(px-5,116),(px+5,116),(px,123)],fill='#ffc65d')
                last=max(f for f in turns if f<=tick)
                key=labels.get(turns[last]['key'],'Wait')
                pen.text((x,609),'Requested   '+key,font=text,fill=color)
            if at<=tick<=at+8:
                pen.text((314,49),'Gold marker   /   intended left edge',font=small,fill='#ffc65d')
            elif at+8<tick<=at+40:
                pen.text((314,49),'Original moved one column past the target',font=small,fill='#ffc65d')
            if landing and tick>=max(landing['installed_frame'],landing['candidate_frame']):
                pen.text((314,49),'Gaps below the pile   /   %d vs %d' % (landing['installed_holes'],landing['candidate_holes']),font=small,fill='#ffc65d')
            if tick==at+5:
                im.save(HERE/'overshoot.png')
            process.stdin.write(im.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError('Video encoder failed')


if __name__=='__main__':
    render()
