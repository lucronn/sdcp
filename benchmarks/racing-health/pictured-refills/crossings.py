"""Check moving refills at the score against subsequent pictures of the clear road."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import ImageChops


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def inspect_race(agent, race):
    frames = {}
    for row in rows(race / 'packets.jsonl'):
        frames.update({round(seconds * 20): key for seconds, key in row['frames']})

    @lru_cache(maxsize=64)
    def board(frame):
        key = frames[frame]
        data = (race / 'pictures' / (key + '.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return agent.track_image(data)

    @lru_cache(maxsize=64)
    def squares(frame):
        if frame not in frames:
            return ()
        pictured = board(frame)
        if pictured is None:
            return ()
        # Read saturated blue cores well below the score. This oracle needs
        # three successive square sightings at the same horizontal position.
        patch = pictured.crop((0, 25, 98, 90))
        red, green, blue = patch.split()
        mask = ImageChops.darker(red.point(lambda x: 255 if x < 95 else 0),
                                 blue.point(lambda x: 255 if x > 209 else 0))
        mask = ImageChops.darker(mask, green.point(lambda x: 255 if 100 < x < 185 else 0))
        found = []
        for l, t, r, b in agent.component_boxes(mask):
            if not (5 <= r-l <= 10 and 5 <= b-t <= 10 and 1 <= t and b < patch.height):
                continue
            if mask.crop((l, t, r, b)).histogram()[255] >= .65 * (r-l) * (b-t):
                found.append((round((l+r-1)/2), round((t+b-1)/2) + 25))
        return found

    checked = {}
    for frame in sorted(f for f in frames if f % 4 == 0):
        for cx, cy in squares(frame):
            if not (10 <= cx < 84 and 28 <= cy <= 52):
                continue
            for x1, y1 in squares(frame + 1):
                delta = y1 - cy
                if abs(x1-cx) > 1 or not 4 <= delta <= 13:
                    continue
                if not any(abs(x2-cx) <= 1 and y2-y1 == delta for x2, y2 in squares(frame+2)):
                    continue
                for prior in range(frame-1, frame-12, -1):
                    predicted = cy - (frame-prior) * delta
                    if not 8 <= predicted < 24 or prior not in frames:
                        continue
                    row = checked.get(prior)
                    if row and row['distance_to_witness'] <= frame-prior:
                        continue
                    raw = agent.race_colors(board(prior)).pickups
                    trial = agent.race_pickups_under_score(raw)
                    # Use the middle 5x5 of the expected 8x8 moving square.
                    box = (cx-2, predicted-2, cx+3, predicted+3)
                    original = raw.crop(box).histogram()[255]
                    kept = trial.crop(box).histogram()[255]
                    # The public game's refills start at least a quarter-board from
                    # the left. Test overlap separately in a copy of the actual image.
                    # Move only the observed blue square pixels over the first digit.
                    picture = board(prior)
                    source = (cx-4, predicted-4, cx+4, predicted+4)
                    shifted = picture.copy()
                    shifted.paste(picture.crop(source), (11, predicted-4), raw.crop(source))
                    shifted_raw = agent.race_colors(shifted).pickups
                    shifted_blue = agent.race_pickups_under_score(shifted_raw)
                    middle = (13, predicted-2, 18, predicted+3)
                    moved_core = raw.crop(box)
                    preserved = ImageChops.darker(shifted_blue.crop(middle), moved_core).histogram()[255]
                    checked[prior] = dict(frame=prior, image=frames[prior], middle=[cx, predicted],
                                          witness_frame=frame, distance_to_witness=frame-prior,
                                          speed=delta, original=original, retained=kept,
                                          retained_when_placed_on_counter=preserved)
    return [checked[k] for k in sorted(checked)]


def check(players, archive, output):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent
    result = {}
    for road in ('f', 'e', 'k', 'l', 'stock', 'm', 'n', 'mac-f'):
        name = 'f' if road == 'mac-f' else road
        result[road] = inspect_race(agent, archive / road / (name + '-release'))
    samples = [s for group in result.values() for s in group]
    visible = [s for s in samples if s['original'] >= 16]
    summary = dict(sampled=len(samples), visibly_blue=len(visible),
                   full_retention=sum(s['original'] == s['retained'] for s in visible),
                   at_least_half_retained=sum(2*s['retained'] >= s['original'] for s in visible),
                   original_pixels=sum(s['original'] for s in visible),
                   retained_pixels=sum(s['retained'] for s in visible),
                   centers_inside_score=sum(10 <= s['middle'][0] < 64 for s in visible),
                   overlapping_copies_full=sum(s['original'] == s['retained_when_placed_on_counter'] for s in visible),
                   overlapping_copies_pixels=sum(s['retained_when_placed_on_counter'] for s in visible))
    output.write_text(json.dumps(dict(summary=summary, sightings=result), indent=2) + '\n')
    print(summary, flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('players', 'archive', 'output'):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    check(args.players.resolve(), args.archive.resolve(), args.output)
