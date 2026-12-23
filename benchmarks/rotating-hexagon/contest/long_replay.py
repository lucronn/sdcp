"""Show the full two-minute board sequences from the native Ubuntu camera pairs."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
import subprocess
import sys

from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from records import read, timeline, photo
from film import text, PAPER, INK, MUTED, GREEN


def render(root,output):
    results=read(HERE/'results.json')
    pairs=results['pairs']
    boards={}
    for course in ('august','october'):
        attempt=pairs[course]['selected_attempt']
        folder=root/course/'evidence'/attempt
        entry=pairs[course]['attempts'][attempt]
        boards[course]=[(folder/role, timeline(folder/role)[1],entry['players'][role]) for role in ('start','steering')]
    @lru_cache(maxsize=40)
    def view(folder,digest):
        return photo(folder/'pictures',digest).resize((500,438),Image.Resampling.LANCZOS)
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','20',
          '-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
        for i in range(640):
            canvas=Image.new('RGB',(1280,720),PAPER)
            draw=ImageDraw.Draw(canvas)
            if i<480:
                name='august' if i<240 else 'october'
                text(draw,(44,30),f'Two minutes on the {name.title()} board',44,True)
                text(draw,(46,96),'Same seed on both sides. The full game is shown at 10× speed.',25,color=MUTED)
                tick=1+round((i%240)*2395/239)
                for j,(folder,frames,player) in enumerate(boards[name]):
                    x=74+j*625
                    text(draw,(x,150),('Click once and wait','Click and steer by color')[j],30,True)
                    at=min(frames,key=lambda k:abs(k-tick))
                    canvas.paste(view(folder,frames[at]),(x,196))
                    text(draw,(x,651),f"Final score   {player['score']['value']}",29,True,GREEN if j else INK)
                text(draw,(534,687),f'Game clock   {tick/20:5.1f} s',20,color=MUTED)
            else:
                text(draw,(45,36),'What happened on the two new boards',46,True)
                text(draw,(47,110),'The scores below come from the game screen on Ubuntu.',25,color=MUTED)
                for x,t in ((61,'Board'),(466,'Click once'),(846,'Click and steer')):
                    text(draw,(x,210),t,30,True,MUTED)
                for j,(name,rows) in enumerate(boards.items()):
                    y=280+90*j
                    text(draw,(61,y),name.title(),40,True)
                    for x,(_,_,player) in zip((466,846),rows,strict=True):
                        text(draw,(x,y),str(player['score']['value']),42,True,GREEN if x==846 else INK)
                stock=[pairs[n]['attempts'][pairs[n]['selected_attempt']] for n in pairs if n not in boards]
                moves=sum(r['controls']['matching'] for r in stock)
                frames=sum(r['pictures']['matching'] for r in stock)
                text(draw,(61,493),f'Four public games   {moves:,} matching decisions, {frames:,} matching pictures.',29,True)
                text(draw,(61,623),'Hextris by Logan Engstrom, Garrett Finucane, Noah Moroze and Michael Yang.',21,color=MUTED)
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Video encoder failed')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    render(args.directory.resolve(),args.output.resolve())
