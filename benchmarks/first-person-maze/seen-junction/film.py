"""Replay the same February clock on two original cameras, with both final scorecards."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from measure import HERE, read
from distant_step import journal
from survey_review import command, photo


def render(release, trial, measurement, output):
    games = release, trial
    data = read(measurement)
    story = read(HERE/'original-openings.json')['February']['openings'][0]
    first = round(20*story['seconds'])
    straight = round(20*story['turn_seconds'])
    recordings = [journal(game) for game in games]
    frames = [j[3] for j in recordings]
    commands = [{r['frame']: command(r) for r in j[1] if command(r)} for j in recordings]
    if (not data['same_opening'] or data['comparison']['controls']['first_changed_seconds']!=first/20
            or frames[0][first]!=frames[1][first] or frames[0][straight]!=frames[1][straight]
            or commands[0][first][0]!='d' or commands[1][first][0]!='ArrowLeft'):
        raise ValueError('These two cameras do not show the registered February decision')
    cards=[data[k]['card'] for k in ('baseline','trial')]
    finish=[round(card['first_of_three_result_frames']['seconds']*20) if card['verified_finish'] else None for card in cards]
    first_finish=min(t for t in finish if t is not None)
    ends=[t if t is not None else max(camera) for t,camera in zip(finish,frames,strict=True)]
    panel_x=(42,672)
    font=HERE.parents[2]/'site/fonts/dm-sans.ttf'
    title, subtitle, label, small = [ImageFont.truetype(str(font),n) for n in (39,24,27,21)]
    ink,secondary,accent='#f8f6ef','#c5d4d1','#f2ce81'
    names=('Previous release','Junction trial')
    controls={'ArrowLeft':'Turn left','ArrowRight':'Turn right','w':'Walk forward','a':'Step left','d':'Step right'}

    @lru_cache(maxsize=16)
    def view(i, tick):
        with photo(games[i],frames[i][tick]) as image:
            return image.crop((200,80,800,680)).resize((485,485),Image.Resampling.LANCZOS)

    def draw_frame(tick,chapter):
        page=Image.new('RGB',(1280,720),'#15242a')
        draw=ImageDraw.Draw(page)
        draw.text((40,16),'Which way at the junction?',font=title,fill=ink)
        if chapter=='straight':
            caption='Before turning, both players see a long corridor straight ahead.'
        elif chapter=='side':
            caption='The opening on the right has a flat end wall. Both players see the same picture.'
        elif chapter=='finish':
            caption="The first finish on the organizer's camera"
        elif chapter=='scores':
            caption='The times printed by the game'
        else:
            caption=f'February practice maze   ·   Same game clock   ·   {tick/20:.2f} s'
        draw.text((42,73),caption,font=subtitle,fill=secondary)
        for i,x in enumerate(panel_x):
            pos=ends[i] if chapter=='scores' else tick
            draw.text((x,119),names[i],font=label,fill=ink)
            if pos in frames[i]:
                page.paste(view(i,pos),(x+31,162))
            else:
                draw.text((x+31,345),'No camera frame delivered',font=small,fill=secondary)
            if chapter=='scores':
                clock=cards[i].get('printed_time')
                footer='Finished in '+'.'.join(clock.rsplit(':',1)) if finish[i] is not None else 'Timed out'
            elif chapter=='straight':
                footer='Visible floor ahead   ·   4.2 passage widths'
            elif chapter=='side':
                footer=('Step right into the branch','Turn back to the longer view')[i]
            elif finish[i] is not None and pos>=finish[i]:
                footer='Finish confirmed'
            else:
                start=max((t for t in commands[i] if t<=pos),default=None)
                if start is None:
                    footer='Waiting for the first move'
                else:
                    key,held=commands[i][start]
                    footer=f'Last move   {controls.get(key,key)}   ·   {held} frames'
            draw.text((x,665),footer,font=small,fill=accent)
        return page

    timeline=([(straight,'straight')]*30+[(t,'route') for t in range(straight,first)]
              +[(first,'side')]*42+[(t,'route') for t in range(first,first+142)]
              +[(t,'finish') for t in range(first_finish-26,first_finish+14)]
              +[(0,'scores')]*65)
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
         '-r','20','-i','-','-an','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for tick,chapter in timeline:
            proc.stdin.write(draw_frame(tick,chapter).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('Could not encode the registered game cameras')
    return len(timeline)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for n in ('release','trial','measurement','output'):
        cli.add_argument(n,type=Path)
    args=cli.parse_args()
    print(render(args.release,args.trial,args.measurement,args.output),'frames')
