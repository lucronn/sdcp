"""Run both ordinary players on original grid JPEGs and verify the recorded arm's steering."""
from argparse import ArgumentParser
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
from math import hypot
from pathlib import Path
import sys
from unittest.mock import patch

from PIL import Image, ImageDraw


def digest(data):
    return sha256(data).hexdigest()


@contextmanager
def installed(build):
    modules = (build / 'modules').resolve()
    sys.path.insert(0, str(modules))
    try:
        import agent
        assert Path(agent.__file__).resolve().parent == modules
        yield agent
    finally:
        sys.path.remove(str(modules))
        for name, target in list(sys.modules.items()):
            path = getattr(target, '__file__', None)
            if path and Path(path).resolve().parent == modules:
                del sys.modules[name]


def steering(tool, params):
    if tool == 'sequence':
        keys = {tuple(step.get('keys', ())) for step in params['steps']}
        assert len(keys) == 1, 'Flight sequence changed movement within a single turn'
        return list(keys.pop())
    assert tool in ('click', 'skip'), tool
    return []


def nonmovement(action):
    return [action.tool, {key: ([{k: v for k, v in step.items() if k != 'keys'} for step in value]
                                if key == 'steps' else value) for key, value in action.params.items()}]


class Tape:
    def __init__(self, kit, game):
        from gga import protocol
        self.protocol = protocol
        self.game = game
        data = (game / 'turns.jsonl').read_bytes()
        self.ledger_hash = digest(data)
        self.rows = {r['frame']: r for line in data.splitlines() if (r := json.loads(line))}
        assert list(self.rows) == list(range(4, 12000, 4)) and len(data.splitlines()) == 2999
        registry = json.loads((kit / 'games.json').read_bytes())['games']['asteroid_capitalist']
        self.info = {key: registry[key] for key in ('controls', 'description', 'title', 'genre')}
        self.info.update(width=1600, height=1000, game_id='asteroid_capitalist', fps=20, grid_frames=4)
        self.tools = protocol.tools(1600, 1000)

    def observation(self, frame):
        row = self.rows[frame]
        jpeg = (self.game / 'decision-pictures' / (row['image_sha256'] + '.jpg')).read_bytes()
        assert digest(jpeg) == row['image_sha256'] and row['seconds'] == frame / 20
        assert (row['fps'], row['grid_frames']) == (20, 4)
        earlier = self.rows.get(frame - 4, {})
        receipt = row['previous']
        held = {}
        if earlier.get('tool') == 'sequence' and receipt.get('ok') and receipt.get('tool') == 'sequence':
            last = earlier['params']['steps'][-1]
            held = {key: last.get(key, []) for key in ('keys', 'buttons')}
        # Only the decision JPEG survived. Supplying just that packet exercises the
        # real aim fallback, without inventing intermediate pictures for lead aiming.
        return self.protocol.Observation(image=jpeg, frame=frame, elapsed_s=row['seconds'],
                                        frames=[(row['seconds'], jpeg)], held=held,
                                        last_action=receipt, info=self.info)

    def window(self, frame, samples, accepted):
        rows = [self.rows[f] for f in range(frame, frame + 16, 4)]
        count = [s['reserves'] for s in samples]
        assert len(set(r['image_sha256'] for r in rows)) == 4
        assert count[0] == count[1] == count[2] + 1 and count[2] == count[3]
        assert all(row.get('ships') in (None, n) for row, n in zip(rows, count))
        return dict(source_frame=frame, confirmed_frame=frame + 12, first_lower_frame=frame + 8,
                    position=samples[0]['ship'], keys=samples[0]['keys'], reserves=count,
                    source_receipt=rows[1]['previous'], accepted=accepted,
                    pictures=[{'frame':r['frame'], 'sha256':r['image_sha256']} for r in rows])


def replay(module, tape, trial):
    player = module.Agent()
    turns, attempts, fires, losses = {}, [], [], []
    motions = []
    normal = player.movement

    def movement(ship, *channels, **kw):
        keys = normal(ship, *channels, **kw)
        motions.append(dict(ship=ship if player.missing == 0 else None, shield=kw.get('shield'),
                            corner=player.corner, keys=list(keys)))
        return keys

    player.movement = movement
    frame = 0
    count = None
    if trial:
        old_read, old_observe, old_record = module.pictured_reserves, module.PatrolLosses.observe, module.PatrolLosses.record

        def read(image):
            nonlocal count
            count = old_read(image)
            return count

        def observe(memory, *args):
            region = old_observe(memory, *args)
            if region is not None:
                attempts.append(dict(frame=frame, sources=[region.first.frame, region.second.frame]))
            return region

        def record(memory, sight):
            losses.append(sight.frame)
            return old_record(memory, sight)

        module.pictured_reserves, module.PatrolLosses.observe, module.PatrolLosses.record = read, observe, record
    try:
        for frame, row in tape.rows.items():
            count = None
            motions.clear()
            action = player.step(tape.observation(frame), tape.tools)
            checked = tape.protocol.validate(action.tool, action.params, 1600, 1000)
            keys = steering(action.tool, checked)
            usual = motions[0] if motions else dict(ship=None, shield=None, corner=player.corner, keys=[])
            if trial and attempts and attempts[-1]['frame'] == frame and keys != usual['keys']:
                fires.append(dict(**attempts[-1], seconds=frame / 20, position=usual['ship'],
                                  old_waypoint=usual['corner'], new_waypoint=player.corner,
                                  old_keys=usual['keys'], new_keys=keys, jpeg=row['image_sha256']))
            turns[frame] = dict(tool=action.tool, keys=keys, nonmovement=nonmovement(action),
                                ship=usual['ship'], shield=usual['shield'], reserves=count)
    finally:
        if trial:
            module.pictured_reserves, module.PatrolLosses.observe, module.PatrolLosses.record = old_read, old_observe, old_record
    return turns, attempts, fires, losses


def recorded_evidence(tape, actual, optics, applied):
    """Independently classify photographed reserve drops against the recorded steering."""
    losses, regions, visits = [], [], []
    for frame in tape.rows:
        if frame + 12 not in tape.rows:
            break
        frames = list(range(frame, frame + 16, 4))
        counts = [optics[f]['reserves'] for f in frames]
        if any(n is None for n in counts) or counts[0] != counts[1] or counts[1] != counts[2] + 1 or counts[2] != counts[3]:
            continue
        accepted = all(applied(tape.rows[f+4]['previous'], actual[f]['tool'], f, f+4) and
                       not tape.rows[f+4]['previous'].get('refused') for f in frames[:-1])
        samples = [dict(actual[f], reserves=optics[f]['reserves']) for f in frames]
        window = tape.window(frame, samples, accepted)
        losses.append(window)
        sample = actual[frame]
        if not accepted or sample['ship'] is None or sample['shield'] is not None or not sample['keys']:
            continue
        for region in regions:
            if near(sample, region):
                if len(region) == 1:
                    region.append(window)
                break
        else:
            if len(regions) < 64:
                regions.append([window])
    for region in regions:
        if len(region) != 2:
            continue
        confirmation = region[-1]['confirmed_frame']
        count = {'all': 0, 'before_or_at_learning': 0, 'later': 0, 'later_nonloss_visits': 0}
        first = None
        loss_frames = {event['source_frame'] for event in losses}
        for frame, sample in actual.items():
            if sample['shield'] is not None or optics[frame]['reserves'] is None or not near(sample, region):
                continue
            count['all'] += 1
            if frame <= confirmation:
                count['before_or_at_learning'] += 1
            else:
                first = frame if first is None else first
                count['later'] += 1
                count['later_nonloss_visits'] += frame not in loss_frames
        visits.append(dict(sources=[ev['source_frame'] for ev in region], first_later_visit=first, **count))
    return losses, visits


def near(sample, region):
    return (sample['ship'] is not None and sample['keys'] == region[0]['keys'] and
            all(hypot(sample['ship'][0] - w['position'][0], sample['ship'][1] - w['position'][1]) <= 8 for w in region))


def flight_state(player):
    return deepcopy({key: getattr(player, key) for key in
                     ('corner', 'last_ship', 'missing', 'seen_shields', 'elapsed', 'patrol')})


def different_image(obs, edit):
    with Image.open(BytesIO(obs.image)) as source:
        image = source.convert('RGB')
    edit(image)
    data = BytesIO()
    image.save(data, 'JPEG', quality=95, subsampling=0)
    jpeg = data.getvalue()
    return replace(obs, image=jpeg, frames=[(obs.elapsed_s, jpeg)])


def adverse(module, tape, switch):
    """Branch from states reached by ordinary steps immediately before the real cues."""
    player = module.Agent()
    a, b = switch['sources']
    pivot = switch['frame']
    needed = {a, b, pivot-4, pivot, pivot+4}
    saved = {}
    for frame in range(4, pivot+8, 4):
        if frame in needed:
            saved[frame] = flight_state(player)
        player.step(tape.observation(frame), tape.tools)

    def restore(frame):
        player.__dict__.update(deepcopy(saved[frame]))

    def armed():
        return any(region.second and [region.first.frame, region.second.frame] == [a,b]
                   for region in player.patrol.regions)

    def gate(name, passed):
        assert passed, name
        tests.append(name)

    tests = []
    restore(b)
    gate('one prior loss does not arm a change', not armed() and not any(r.second for r in player.patrol.regions))
    menu = tape.observation(4)
    for label, offset, edit in [
        ('refused source movement', 4, lambda o: replace(o, last_action=dict(o.last_action, refused=True))),
        ('wrong receipt tool', 4, lambda o: replace(o, last_action=dict(o.last_action, tool='skip'))),
        ('late receipt', 4, lambda o: replace(o, last_action=dict(o.last_action, received_frame=o.frame+1))),
        ('unacknowledged source movement', 4, lambda o: replace(o, last_action={})),
        ('dropped input in loss window', 8, lambda o: replace(o, last_action=dict(o.last_action, dropped=[{'code':'input_failed'}]))),
        ('reordered camera', 8, lambda o: replace(o, frames=[(o.elapsed_s+.05,o.image), (o.elapsed_s,o.image)])),
        ('wrong frame clock', 4, lambda o: replace(o, elapsed_s=o.elapsed_s+.1)),
        ('unread reserve counter', 8, lambda o: different_image(o, lambda im: ImageDraw.Draw(im).rectangle((560,0,630,40), fill=(0,0,0)))),
        ('stale image', 4, lambda o: replace(o, image=tape.observation(b).image, frames=[(o.elapsed_s,tape.observation(b).image)])),
        ('contradictory count', 8, lambda o: replace(o, image=tape.observation(b-4).image, frames=[(o.elapsed_s,tape.observation(b-4).image)])),
        ('menu breaks four-picture evidence', 4, lambda o: replace(o, image=menu.image, frames=[(o.elapsed_s,menu.image)])),
        ('unobserved source ship', 0, lambda o: different_image(o, lambda im: ImageDraw.Draw(im).rectangle((0,40,1599,999), fill=(32,32,32)))),
    ]:
        restore(b)
        for frame in range(b, b+16, 4):
            obs = tape.observation(frame)
            player.step(edit(obs) if frame == b+offset else obs, tape.tools)
        gate(label, not armed())

    # Change one factor of the source sighting at a time. The distance case
    # uses an earlier original grid picture with the same displayed reserves.
    source = tape.observation(b)
    earlier_image = tape.observation(b-8).image
    distant = replace(source, image=earlier_image, frames=[(source.elapsed_s, earlier_image)])
    def blue_trail(im):
        ImageDraw.Draw(im).rectangle((144,208,224,264), fill=(30,30,230))
    other_keys = different_image(source, blue_trail)
    for label, alternative, expect_near in (
        ('same accepted direction outside the learned radius', distant, False),
        ('same ship position but a different accepted direction', other_keys, True),
    ):
        restore(b)
        anchor = next(r.first for r in player.patrol.regions if r.first.frame == a)
        player.step(alternative, tape.tools)
        sight = player.patrol.window[-1]
        distance = hypot(anchor.ship[0]-sight.ship[0], anchor.ship[1]-sight.ship[1])
        assert bool(sight.keys) and (distance <= 8) == expect_near and (sight.keys != anchor.keys) == expect_near
        for frame in range(b+4,b+16,4):
            player.step(tape.observation(frame), tape.tools)
        gate(label, not armed() and any(r.first.frame == b for r in player.patrol.regions))

    restore(b)
    for frame in (b, b+8, b+12):
        player.step(tape.observation(frame), tape.tools)
    gate('missing decision interval', not armed())
    restore(pivot)
    gate('second separate drop arms the region', armed() and not any(r.used for r in player.patrol.regions))
    obs = tape.observation(pivot)
    action = player.step(obs, tape.tools)
    gate('actual repeat changes the normal movement', steering(action.tool, action.params) == switch['new_keys'])
    gate('one diversion spends the learned region', sum(region.used for region in player.patrol.regions) == 1)

    # Return the camera to a title, then present a short recorded approach
    # on a later grid. The already-spent, optically learned region persists.
    after = tape.observation(pivot+4)
    player.step(replace(after, image=menu.image, frames=[(after.elapsed_s,menu.image)]), tape.tools)
    for old_frame in range(pivot-32,pivot+4,4):
        old = tape.observation(old_frame)
        frame = old_frame + 40
        receipt = {k: (v+40 if k in ('frame','run_frame','received_frame') else v)
                   for k,v in old.last_action.items()}
        shifted = replace(old, frame=frame, elapsed_s=frame/20, frames=[(frame/20,old.image)], last_action=receipt)
        repeated = player.step(shifted, tape.tools)
    spent = next(r for r in player.patrol.regions if r.first.frame == a)
    repeated_keys = steering(repeated.tool, repeated.params)
    gate('spent region receives the usual action on another matching approach',
         spent.used and spent.matches(player.last_ship, tuple(repeated_keys)) and repeated_keys == switch['old_keys'])

    for label, next_obs in (
        ('game clock resets', tape.observation(4)),
        ('relaunch resets same brief', replace(obs, last_action=dict(obs.last_action, dropped=[{'code':'relaunch'}]))),
        ('different public brief and early game routing', replace(obs, info=dict(obs.info, game_id='other', title='Other',
                                                        controls='Press Space to start.', description='Solve a puzzle.'))),
        ('unsupported viewport', replace(obs, info=dict(obs.info,width=800,height=500))),
        ('unsupported native dimensions', different_geometry(obs)),
    ):
        restore(pivot)
        player.step(next_obs, tape.tools)
        gate(label, not player.patrol.regions)

    restore(pivot)
    player.step(replace(obs, image=menu.image, frames=[(obs.elapsed_s,menu.image)]), tape.tools)
    gate('in-episode menu retains learned region and clears sightings', armed() and not player.patrol.window)
    restore(pivot)
    unread = different_image(obs, lambda im: ImageDraw.Draw(im).rectangle((560,0,630,40), fill=(0,0,0)))
    player.step(unread, tape.tools)
    gate('unread current visit abstains', armed() and not any(r.used for r in player.patrol.regions))
    restore(pivot)
    absent = different_image(obs, lambda im: ImageDraw.Draw(im).rectangle((0,40,1599,999), fill=(32,32,32)))
    player.step(absent, tape.tools)
    gate('remembered hull cannot divert without a fresh sighting',
         player.last_ship is not None and player.missing and not any(r.used for r in player.patrol.regions))

    restore(pivot-4)
    shield_positions = []
    normal = player.movement
    def watch_shield(*args, **kwargs):
        shield_positions.append(kwargs.get('shield'))
        return normal(*args, **kwargs)
    player.movement = watch_shield
    for frame in (pivot-4, pivot):
        source = tape.observation(frame)
        def shield(im):
            draw = ImageDraw.Draw(im)
            draw.rectangle((300,240,405,345), fill=(37,37,37))
            draw.rectangle((344,284,367,307), fill=(255,255,255))
        player.step(different_image(source, shield), tape.tools)
    gate('stable pictured shield receives movement priority',
         armed() and shield_positions[-1] is not None and not any(r.used for r in player.patrol.regions))
    return tests


def different_geometry(obs):
    with Image.open(BytesIO(obs.image)) as im:
        output = BytesIO()
        im.resize((800,500)).save(output, 'JPEG')
    data = output.getvalue()
    return replace(obs, image=data, frames=[(obs.elapsed_s,data)])


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ('parent_build','candidate_build','kit','game','output'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--replay-only', action='store_true')
    cli.add_argument('--recorded-arm', choices=('parent','candidate'), default='parent')
    args = cli.parse_args()
    sys.path.insert(0, str(args.kit.resolve()))
    tape = Tape(args.kit, args.game)
    with installed(args.parent_build) as module:
        parent = replay(module, tape, False)[0]
    with installed(args.candidate_build) as module:
        from action_receipt import applied
        candidate, attempts, fires, certified = replay(module, tape, True)
        actual = parent if args.recorded_arm == 'parent' else candidate
        signatures = {frame: (v['tool'], v['keys']) for frame, v in actual.items()}
        for frame, row in tape.rows.items():
            assert signatures[frame] == (row['tool'], steering(row['tool'],row['params'])), frame
        assert all(parent[f]['nonmovement'] == candidate[f]['nonmovement'] for f in parent)
        differences = [f for f in parent if parent[f]['keys'] != candidate[f]['keys']]
        boundary = differences[0] if differences else None
        if boundary is not None:
            assert fires and fires[0]['frame'] == boundary
        visible = lambda f: args.recorded_arm == 'candidate' or boundary is None or f <= boundary
        fires = [v for v in fires if visible(v['frame'])]
        attempts = [v for v in attempts if visible(v['frame'])]
        losses, visits = recorded_evidence(tape, actual, candidate, applied)
        by_source = {ev['source_frame']:ev for ev in losses}
        assert all(f in by_source for f in certified if visible(f + 12))
        for event in fires:
            event['losses'] = [by_source[f] for f in event['sources']]
            assert all(loss['accepted'] and loss['position'] is not None for loss in event['losses'])
            event['keys_recorded'] = actual[event['frame']]['keys']
            event['following_receipt'] = tape.rows.get(event['frame']+4, {}).get('previous')
        assert len({tuple(x['sources']) for x in fires}) == len(fires)
        tests = ['2999 verified decision JPEGs and consecutive grid frames',
                 '2999 ordinary recorded-arm tool and steering matches',
                 '2999 legal actions per player and identical main-picture pointer and button decisions',
                 'candidate source events checked against independent reserve windows and accepted movement',
                 'at most one directional intervention per learned region']
        if not args.replay_only:
            assert fires, 'The focused adverse branches use the historical stock tape with a real firing cue'
            tests.extend(adverse(module, tape, fires[0]))
    report = dict(passed=True,tests=len(tests),checks=tests,recorded_arm=args.recorded_arm,ledger_sha256=tape.ledger_hash,
                  verified_pictures=len(tape.rows),recorded_steering_matches=len(actual),
                  full_intermediate_pointer_frames_retained=False,
                  main_picture_pointer_comparisons=len(actual),first_different_steering_frame=boundary,
                  policy_trace_through_frame=(max(tape.rows) if args.recorded_arm=='candidate' or boundary is None else boundary),
                  note='Main-picture replay checks steering. Recorded lead-aim pointer paths need intermediate pictures.',
                  confirmed_losses=losses,learned_regions_on_recorded_route=visits,
                  eligible_waypoint_trials=attempts,switch_count=len(fires),switches=fires)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(passed=True, tests=len(tests), switches=len(fires), first=boundary,
                          losses=len(losses), recorded_steering_matches=len(actual))))


if __name__ == '__main__':
    main()
