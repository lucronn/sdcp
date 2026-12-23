"""Show the original menu, the observed start gesture and two genuine runs of the same puzzle."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from records import HERE, photo, read, timeline

INK='#182b25'
MUTED='#4c6258'
PAPER='#f6f3e9'
GREEN='#006b48'


@lru_cache(maxsize=20)
def font(size,bold):
    family='dm-sans-bold.ttf' if bold else 'dm-sans.ttf'
    return ImageFont.truetype(str(HERE.parents[1]/'site/fonts'/family),size)


def text(draw,point,value,size,bold=False,color=INK):
    draw.text(point,value,font=font(size,bold),fill=color,anchor='lt')


def render(root,output):
    report=read(HERE/'results.json')
    runs=report['runs']
    chosen='mac/march'
    scenes=[('mac/december/release','mac/december/start'),(chosen+'/start',chosen+'/steering')]
    frames={name:timeline(root/name)[1] for pair in scenes for name in pair}
    @lru_cache(maxsize=32)
    def shot(key):
        return photo(root/'pictures',key).resize((500,438),Image.Resampling.LANCZOS)
    initial=next(c for c in runs[chosen+'/steering']['commands'] if c['tool']=='press_key')
    first_turn=initial['frame']
    anchor=next(c for c in runs['mac/december/start']['commands'] if c['tool']=='click')
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','20',
             '-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as enc:
        for frame in range(32*20):
            part=frame//160
            scene_frame=frame%160
            canvas=Image.new('RGB',(1280,720),PAPER)
            draw=ImageDraw.Draw(canvas)
            if part<3:
                pair=scenes[int(part>0)]
                if part==0:
                    title='The released player never left this screen'
                    subtitle='Same puzzle and controls. The trial found the triangular play button.'
                    labels=('Released notebook','Pictured-start notebook')
                    details=('149 skips in 30 seconds',f"One click at {anchor['frame']/20:.2f} seconds")
                    tick=1+scene_frame
                else:
                    labels=('Pictured start, no turns','Camera-driven turns')
                    title='Same incoming pieces. Different landings.' if part==1 else 'The last four seconds of the March board'
                    subtitle='March was one of two new seeds registered before the steering trial.' if part==1 else 'Both boards ran for 30 game seconds.'
                    tick=(max(1,first_turn-20) if part==1 else 517)+scene_frame//2
                    details=tuple(f"Final score   {runs[name]['pictured_score']} points" for name in pair)
                text(draw,(44,27),title,43,True)
                text(draw,(46,93),subtitle,24,color=MUTED)
                for i,name in enumerate(pair):
                    x=77+620*i
                    text(draw,(x,143),labels[i],28,True)
                    key=min(frames[name],key=lambda t:abs(t-tick))
                    canvas.paste(shot(frames[name][key]),(x,190))
                    text(draw,(x,650),details[i],26,True,GREEN if i else INK)
                text(draw,(533,684),f"Game clock   {tick/20:.2f} s",19,color=MUTED)
            else:
                text(draw,(46,30),'What the game screen scored',46,True)
                text(draw,(48,102),'Final score after 30 game seconds. Both players could start the game.',25,color=MUTED)
                for x,label in ((55,'Host and board'),(557,'Start only'),(901,'With steering')):
                    text(draw,(x,180),label,27,True,MUTED)
                for i,(key,label) in enumerate((('mac/december','Mac · December'),('mac/january','Mac · January'),
                                               ('mac/march','Mac · March, new'),('mac/may','Mac · May, new'),
                                               ('linux/march','Ubuntu · March repeat'))):
                    py=259+69*i
                    p=report['pairs'][key]
                    text(draw,(55,py),label,29,True)
                    text(draw,(557,py),str(p['start']),31)
                    text(draw,(901,py),str(p['steering']),31,True,GREEN)
                text(draw,(55,654),'Hextris by Logan Engstrom, Garrett Finucane, Noah Moroze and Michael Yang.',20,color=MUTED)
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Video encoder failed')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('recordings',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    render(args.recordings,args.output)
