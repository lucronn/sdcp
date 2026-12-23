"""Replay the first steering difference after the car-center correction."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-cap'))
from race_packets import CATALOG, restore

SCORE_REGION = (0, 0, 64, 32)


@lru_cache(maxsize=160)
def read_picture(path):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == path.stem
    return raw


def recorded_plan(agent, folder, fact):
    driver = agent.Agent()
    planner = agent.track_course
    observed = {}

    def capture(line, hazards, pickups, player, obs, speed, **kwargs):
        observed.update(line=line, hazards=hazards, pickups=pickups, player=player,
                        obs=obs, scroll_speed=speed, **kwargs)
        return planner(**observed)

    catalog = None
    for line in (folder / 'packets.jsonl').read_bytes().splitlines():
        record = json.loads(line)
        catalog = record.get(CATALOG, catalog)
        packet = restore(record, catalog, lambda key: read_picture(folder / 'pictures' / (key + '.jpg')))
        if packet['frame'] < fact['frame']:
            driver.step(SimpleNamespace(**packet), catalog)
            continue
        assert packet['frame'] == fact['frame']
        with patch.object(agent, 'track_course', capture):
            control = driver.step(SimpleNamespace(**packet), catalog)
        assert (control.tool, control.params, record['image']) == (fact['tool'], fact['params'], fact['image'])
        raw = read_picture(folder / 'pictures' / (record['image'] + '.jpg'))
        return observed, agent.track_image(raw)
    raise ValueError(f"Missing recorded frame {fact['frame']} in {folder}")


def with_score_region(base, source):
    field = base.copy()
    field.paste(source.crop(SCORE_REGION), SCORE_REGION[:2])
    return field


def save_comparison(output, pictures, diff):
    crop = (6, 5, 42, 29)
    canvas = Image.new('RGB', (890, 342), '#f8f5ec')
    ink = '#202924'
    fonts = HERE.parents[2] / 'site' / 'fonts'
    title = ImageFont.truetype(str(fonts / 'dm-sans-bold.ttf'), 31)
    label = ImageFont.truetype(str(fonts / 'dm-sans-bold.ttf'), 22)
    body = ImageFont.truetype(str(fonts / 'dm-sans.ttf'), 18)
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 14), 'The score counter changed a steering decision', font=title, fill=ink)
    draw.text((25, 58), 'Road F at 12.8 seconds. Both cameras show the same score.', font=body, fill=ink)
    difference = ImageOps.colorize(diff.convert('L'), '#232d28', '#ffbb7a')
    for left, name, image in ((24, 'Mac camera', pictures['mac']),
                              (319, 'Linux camera', pictures['linux']),
                              (614, 'Refill map differences', difference)):
        draw.text((left, 100), name, font=label, fill=ink)
        crop_image = image.crop(crop).resize((252, 168), Image.Resampling.NEAREST)
        canvas.paste(crop_image, (left, 139))
    draw.text((25, 312), 'Orange marks the 31 pixels the two refill maps classified differently.', font=body, fill=ink)
    canvas.save(output)


def reproduce(root, figure=None):
    sys.path[:0] = [str(root / 'players' / 'trial'), str(root / 'players' / 'kit')]
    import agent

    comparison = json.loads((HERE / 'f-repeat.json').read_bytes())
    facts = comparison['compared_with_mac']['trial']['first_difference']
    assert facts['mac']['frame'] == facts['linux']['frame']
    frame = facts['linux']['frame']
    plans, pictures, details = {}, {}, {}
    for host, batch in (('linux', 'f-repeat'), ('mac', 'mac-f')):
        values, pictures[host] = recorded_plan(agent, root / batch / 'f-trial', facts[host])
        plans[host] = values
        details[host] = dict(image=facts[host]['image'], car=values['player'], speed=values['scroll_speed'])

    diff = ImageChops.difference(plans['mac']['pickups'], plans['linux']['pickups'])
    for host, peer in (('mac', 'linux'), ('linux', 'mac')):
        own, other = plans[host], plans[peer]
        original = agent.track_course(**own)
        swapped_score = with_score_region(own['pickups'], other['pickups'])
        swapped_road = with_score_region(other['pickups'], own['pickups'])
        changed = agent.track_course(**{**own, 'pickups': swapped_score})
        assert changed == agent.track_course(**other) and changed != original
        assert agent.track_course(**{**own, 'pickups': swapped_road}) == original
        details[host].update(original_plan=original, swapped_score_region=changed)
    if figure:
        save_comparison(figure, pictures, diff)
    return dict(frame=frame, seconds=frame / 20, pickup_mask_differences=diff.histogram()[255],
                difference_bounds=diff.getbbox(), exchanged_region=SCORE_REGION, hosts=details)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('verified_folder', type=Path)
    cli.add_argument('--figure', type=Path)
    args = cli.parse_args()
    print(json.dumps(reproduce(args.verified_folder.resolve(), args.figure), indent=2))
