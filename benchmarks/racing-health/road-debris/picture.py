"""Render the participant picture and the two planner maps at 18.60 seconds."""
import argparse
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont
from choices import HERE, load_candidate, read, recorded_plan


def render(race, original, kit, trial, output):
    sys.path[:0] = [str(original), str(kit)]
    import agent
    candidate = load_candidate(trial)
    choice = read(HERE / 'choices.json')['372']
    state, picture = recorded_plan(agent, race, dict(frame=372, image=choice['image'],
        tool=choice['original'][0], params=choice['original'][1]))
    x, y, _ = state['player']
    orange, blue = state['hazards'], state['pickups']
    assert blue.crop((x-8,y-8,x+9,y+9)).getbbox() is None
    def marked(hazards, refills):
        board = Image.new('RGB', picture.size, '#1c2927')
        board.paste('#fbaa23', mask=hazards)
        board.paste('#56baff', mask=refills)
        ImageDraw.Draw(board).rectangle((x-8,y-8,x+8,y+8), outline='#f7f4eb')
        return board
    cleaned = [candidate.solid_racing_marks(mask) for mask in (orange, blue)]
    assert [orange.histogram()[255],cleaned[0].histogram()[255]] == choice['hazard_pixels']
    assert [blue.histogram()[255],cleaned[1].histogram()[255]] == choice['refill_pixels']
    sheet = Image.new('RGB', (1280,720), '#f6f3e9')
    draw = ImageDraw.Draw(sheet)
    def label(x,y,msg,size,bold=False):
        fonts = HERE.parents[2] / 'site/fonts'
        font = ImageFont.truetype(str(fonts / ('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)
        draw.text((x,y),msg,font=font,fill='#182b25',anchor='lt')
    label(42,35,'The racer mistook debris for refills',46,True)
    label(44,107,'Road S at 18.60 seconds. All three panels use the same camera picture.',26)
    for left,title,img in zip((30,451,872),('Game camera','What the driver counted','After the square check'),
                              (picture,marked(orange,blue),marked(*cleaned)), strict=True):
        label(left,188,title,27,True)
        sheet.paste(img.crop((91,134,193,223)).resize((378,330),Image.Resampling.NEAREST),(left,247))
    label(32,606,'Blue marks flag possible refills. Orange marks flag possible obstacles. The outline is the car.',24)
    label(32,662,'The original map counted 87 blue pixels. The square check kept zero.',28,True)
    sheet.save(output)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('race','original','kit','trial','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.race.resolve(),a.original.resolve(),a.kit.resolve(),a.trial.resolve(),a.output)
