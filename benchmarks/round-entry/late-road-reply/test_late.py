"""Replay a recorded road hop through the notebook's ordinary Agent.step."""
import argparse
import base64
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import lzma
from pathlib import Path
import re
import sys
import tarfile
import zlib


PARENT = 'c81683654d1c15579ee4da5d97fe278567c49f8eb1f013a2d2bc00ad79938546'
ARCHIVE = '032dd73407e90344ca7d0ccdad60427df7ddb32e54775f4c90346c9b64fb535d'
KIT = {
    'game.py': 'aa9cc269215df001d8c889c0b0d3f5249b01f6578c24002021697320734b1527',
    'protocol.py': '73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6',
    'lockstep.py': '070cd06303fc877f56c85b0a55d26cb6f3b56a390286b3a9aa216664e08640c2',
}
PRESS = ('press_key', {'key': 'ArrowUp', 'hold_ms': 50})
SKIP = ('skip', {})


def digest(data):
    return sha256(data).hexdigest()


def check_install(notebook, modules):
    hashes = {}
    for cell in json.loads(notebook.read_bytes())['cells']:
        first, _, code = ''.join(cell['source']).partition('\n')
        if first.startswith('%%writefile '):
            name = first.removeprefix('%%writefile ')
            source = code.encode()
        elif first.startswith('# Packed Python module '):
            name = first.removeprefix('# Packed Python module ')
            encoded = re.search(r"b64decode\('([A-Za-z0-9+/=]+)', validate=True\)", code)[1]
            source = zlib.decompress(base64.b64decode(encoded, validate=True))
        else:
            continue
        assert (modules / name).read_bytes() == source, name
        hashes[name] = digest(source)
    assert len(hashes) == 34
    return hashes


class Cameras:
    def __init__(self, path):
        data = path.read_bytes()
        assert digest(data) == ARCHIVE
        self.pictures = {}
        self.packets = {}
        self.actions = {}
        with tarfile.open(fileobj=BytesIO(lzma.decompress(data)), mode='r:') as tar:
            for member in tar.getmembers():
                path = Path(member.name)
                if path.suffix == '.jpg' and path.stem not in self.pictures:
                    data = tar.extractfile(member).read()
                    assert digest(data) == path.stem
                    self.pictures[path.stem] = data
            for name in ('parent', 'trial'):
                folder = 'pairs/cross-' + name + '/'
                def read(filename):
                    return tar.extractfile(folder + filename).read()
                pictures = json.loads(read('pictures.json'))
                requests = list(map(json.loads, read('camera-requests.jsonl').splitlines()))
                turns = list(map(json.loads, read('turns.jsonl').splitlines()))
                self.packets[name] = {}
                self.actions[name] = {}
                for pic, request, turn in zip(pictures, requests, turns, strict=True):
                    frame = pic['frame']
                    assert frame == request['frame'] == turn['frame']
                    self.packets[name][frame] = pic, request
                    self.actions[name][frame] = turn['tool'], turn['params']

    def observe(self, source, original, frame=None):
        frame = original if frame is None else frame
        p, c = self.packets[source][original]
        fields = deepcopy(c['fields'])
        offset = frame - original
        fields['info']['remaining_s'] -= offset / 20
        if offset:
            for step in fields['program']:
                step['start_frame'] += offset
                step['end_frame'] += offset
            for key in ('run_frame', 'received_frame', 'frame'):
                if key in fields['last_action']:
                    fields['last_action'][key] += offset
        strip = [((round(t*20) + offset) / 20, self.pictures[h]) for t, h in p['recent']]
        assert not c['history']
        return protocol.Observation(image=self.pictures[p['image']], elapsed_s=frame / 20,
                                    frame=frame, frames=strip, history=[], held=deepcopy(p['held']), **fields)

    def delivery(self, frame):
        # The passive recording supplies genuinely unpressed traffic through the
        # delayed grid. The successful run supplies the one-frame key program.
        o = self.observe('trial', 108, frame)
        o.frames = self.observe('parent', frame).frames
        o.image = o.frames[-1][1]
        hidden = []
        for boundary in range(108, frame, 4):
            hidden.extend(self.observe('parent', boundary).frames)
        if len(hidden) > 8:
            hidden = [hidden[round(i*(len(hidden)-1)/7)] for i in range(8)]
        o.history = hidden
        # The handout at 104 followed rendering of frame 105. Rendered frames
        # may lag wall-clock receipt; this example has a one-frame difference.
        o.last_action.update(run_frame=frame-2, received_frame=frame-1,
                             wall_latency_s=round((frame-1-105)/20+.001, 3))
        return o


def describe(o):
    def strip(entries):
        return [[round(t*20), digest(jpeg)] for t, jpeg in entries]
    return {'frame': o.frame, 'elapsed_s': o.elapsed_s, 'watchdog_frames': o.info.get('watchdog_frames'),
            'receipt': o.last_action, 'held': o.held, 'program': o.program,
            'program_left_s': o.program_left_s, 'recent': strip(o.frames), 'history': strip(o.history)}


def run(agent, obs):
    result = agent.step(obs, controls)
    protocol.validate(result.tool, result.params, obs.info['width'], obs.info['height'])
    return result.tool, result.params


def prefix(camera):
    bot = Agent()
    for frame in range(4, 105, 4):
        action = run(bot, camera.observe('trial', frame))
        assert action == camera.actions['trial'][frame]
    assert action == PRESS
    return bot


def baseline(camera):
    result = {}
    for delivered in (112, 120):
        bot = prefix(camera)
        log = []
        observations = [camera.delivery(delivered)]
        for offset in (4, 8, 12):
            o = camera.observe('trial', 112, delivered + offset)
            # After our skip the key stays released; keep the original watchdog end.
            o.program = deepcopy(observations[0].program[1:])
            observations.append(o)
        for o in observations:
            reply = run(bot, o)
            road = bot.unfamiliar.crossing
            assert reply == SKIP and road.pending[0] == 104 and not road.acknowledged
            log.append(dict(describe(o), reply=reply, pending=road.pending[0], acknowledged=road.acknowledged))
        result[str(delivered)] = log
    return result


def released(camera, delivery, frame, source='trial', original=112):
    o = camera.observe(source, original, frame)
    o.held = {'keys': [], 'buttons': [], 'pointer': None}
    o.program_left_s = 0.
    o.program = deepcopy(delivery.program[1:])
    o.last_action = {'tool': 'skip', 'ok': True, 'error': None, 'run_frame': frame-3,
                     'received_frame': frame-3, 'frame': frame, 'wall_latency_s': .001}
    return o


def regular_stream(camera):
    # Compare every regular request, including time spent watching the far curb.
    bot = Agent()
    stream = []
    for frame, expected in camera.actions['trial'].items():
        action = run(bot, camera.observe('trial', frame))
        assert action == expected, (frame, action, expected)
        stream.append([frame, *action])
    record = {'turns': len(stream), 'presses': [f for f, tool, _ in stream if tool == 'press_key'],
                          'actions_sha256': digest(json.dumps(stream, separators=(',', ':')).encode()),
                          'last_pictured_row': bot.unfamiliar.crossing.row}
    assert len(stream) == 149 and bot.unfamiliar.crossing.row == len(bot.unfamiliar.crossing.centers)-1

    return record


def current(camera):
    results = {'legal': {}, 'invalid': {}, 'camera': {}, 'reset': {}}
    results['on_time'] = regular_stream(camera)

    for effect in (112, 120):
        bot = prefix(camera)
        road = bot.unfamiliar.crossing
        o = camera.delivery(effect)
        assert run(bot, o) == SKIP and road.acknowledged and road.pending is None and road.row == 0
        assert run(bot, o) == SKIP and road.relocating and road.entered is None
        landed = released(camera, o, effect+4)
        assert run(bot, landed) == PRESS and road.pending[0] == landed.frame and road.row == 1
        lane, measured = road.entered
        seconds = 3/20
        margin = road.radius + 1 + .25/seconds
        assert measured == landed.elapsed_s and lane.clearance(road.x, 0, .25) >= margin
        results['legal'][str(effect)] = {
            'delivery': dict(describe(o), reply=SKIP, repeated_reply=SKIP),
            'landing': dict(describe(landed), source_strip=['trial', 112], row=road.row,
                            occupied_lane_measured_at=measured, clearance=lane.clearance(road.x, 0, .25),
                            required_clearance=margin, reply=PRESS),
        }

    cases = {
        'missing': lambda o: o.last_action.clear(),
        'refused': lambda o: o.last_action.update(ok=False, error='refused'),
        'refusal_indicator': lambda o: o.last_action.update(refused=True),
        'wrong_tool': lambda o: o.last_action.update(tool='click'),
        'replaced': lambda o: o.last_action.update(replaced={'tool':'sequence','released':True}),
        'dropped': lambda o: o.last_action.update(dropped=[{'code':'input_failed','tool':'press_key'}]),
        'substituted': lambda o: o.last_action.update(notice='skip substituted'),
        'stale_effect': lambda o: o.last_action.update(frame=108),
        'old_counted_receipt': lambda o: o.last_action.update(run_frame=105, received_frame=106),
        'before_request': lambda o: o.last_action.update(run_frame=103),
        'receipt_at_effect': lambda o: o.last_action.update(received_frame=o.frame),
        'run_after_received': lambda o: o.last_action.update(run_frame=111, received_frame=110),
        'float_frame': lambda o: o.last_action.update(frame=float(o.frame)),
        'noninteger_counted': lambda o: o.last_action.update(received_frame=110.5),
        'contrary_key': lambda o: o.held.update(keys=['ArrowLeft']),
        'different_program': lambda o: o.program[0].update(keys=['ArrowLeft']),
        'late_program_start': lambda o: o.program[0].update(start_frame=o.frame+1),
        'wrong_duration': lambda o: o.program[0].update(end_frame=o.frame+3),
        'release_mismatch': lambda o: o.program[1].update(keys=['ArrowUp']),
        'missing_program': lambda o: o.program.clear(),
        'malformed_program': lambda o: o.program.__setitem__(0,None),
        'missing_watchdog': lambda o: o.info.pop('watchdog_frames'),
        'wrong_watchdog_type': lambda o: o.info.update(watchdog_frames='200'),
    }
    for name, change in cases.items():
        bot = prefix(camera)
        road = bot.unfamiliar.crossing
        delivery = camera.delivery(112)
        suspect = deepcopy(delivery)
        change(suspect)
        assert run(bot, suspect) == SKIP and not road.acknowledged, name
        assert road.pending is None and road.row == 0 and road.relocating and road.entered is None, name
        # The passive recording supplies a genuinely still-at-the-curb camera
        # independently of whether the disputed input happened to run.
        visible = released(camera, delivery, 116, 'parent', 116)
        visible.program = []
        assert run(bot, visible) == PRESS and road.row == 0 and road.pending[0] == 116, name
        results['invalid'][name] = {'invalid': describe(suspect), 'reply': SKIP, 'movement_credited': False,
                                    'fresh_curb_frame': 116, 'fresh_curb_reply': PRESS}

    for name in ('short_strip', 'strip_clock', 'missing_jpeg', 'unsupported_position', 'no_optical_motion',
                 'conflicting_marker_frames', 'empty_held_after_delivery', 'held_key', 'remaining_program', 'future_key', 'malformed_released_program'):
        bot = prefix(camera)
        road = bot.unfamiliar.crossing
        o = camera.delivery(112)
        assert run(bot, o) == SKIP
        question = released(camera, o, 116, original=120 if name == 'unsupported_position' else 112)
        if name == 'short_strip':
            question.frames.pop(1)
        elif name == 'strip_clock':
            stamp, jpeg = question.frames[1]
            question.frames[1] = stamp + .05, jpeg
        elif name == 'missing_jpeg':
            question.frames[0] = question.frames[0][0], b''
        elif name == 'no_optical_motion':
            question.frames = [(t, question.image) for t, _ in question.frames]
        elif name == 'conflicting_marker_frames':
            # Unchanged curb JPEG at the start and landed JPEG at the end.
            curb = camera.observe('parent', 112, 116)
            question.frames[0] = curb.frames[0]
        elif name == 'empty_held_after_delivery':
            question.held = {}
        elif name == 'held_key':
            question.held['keys'] = ['ArrowUp']
        elif name == 'remaining_program':
            question.program_left_s = .05
        elif name == 'future_key':
            question.program.append(dict(o.program[0], start_frame=117, end_frame=118))
        elif name == 'malformed_released_program':
            question.program = [None]
        assert run(bot, question) == SKIP and road.pending is None and road.relocating, name
        valid = released(camera, o, 120)
        assert run(bot, valid) == PRESS and road.row == 1, name
        results['camera'][name] = {'incomplete': describe(question), 'reply': SKIP,
                                   'fresh_frame': 120, 'fresh_row': road.row, 'fresh_reply': PRESS}

    fresh = Agent()
    for frame in range(4, 105, 4):
        ordinary = camera.observe('trial', frame)
        ordinary.held = {}
        assert run(fresh, ordinary) == camera.actions['trial'][frame]
    results['default_idle_start'] = {'frames': 26, 'empty_held': {}, 'first_hop': 104}

    for kind in ('clock_rewind', 'reload', 'relaunch'):
        bot = prefix(camera)
        old = bot.unfamiliar.crossing
        # An episode can end with an outstanding input and no terminal callback.
        fresh = camera.observe('trial', 4)
        if kind != 'clock_rewind':
            fresh = released(camera, camera.delivery(112), 112, 'parent', 4)
            fresh.program = []
            fresh.last_action['dropped'] = [{'code':kind, 'tool':'press_key', 'reason':'game restarted'}]
        action = run(bot, fresh)
        assert action == run(Agent(), fresh) == SKIP
        new = bot.unfamiliar.crossing
        assert new is not old and new.row == 0 and new.pending is None and new.entered is None
        results['reset'][kind] = {'frame': fresh.frame, 'old_request': 104, 'row': new.row,
                                 'pending': new.pending, 'reply': action}
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['parent', 'candidate'])
    parser.add_argument('notebook', type=Path)
    parser.add_argument('modules', type=Path)
    parser.add_argument('kit', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    modules = check_install(args.notebook, args.modules)
    for filename, expected in KIT.items():
        assert digest((args.kit / 'gga' / filename).read_bytes()) == expected, filename
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent
    from gga import protocol
    controls = protocol.tools(640, 400)
    camera = Cameras(args.archive)
    notebook = digest(args.notebook.read_bytes())
    if args.mode == 'parent':
        assert notebook == PARENT
        outcomes = {'legal': baseline(camera), 'on_time': regular_stream(camera)}
    else:
        assert notebook != PARENT
        outcomes = current(camera)
    results = {'mode': args.mode, 'notebook': notebook, 'modules': modules, 'organizer': KIT,
               'archive': ARCHIVE, 'fps': 20, 'grid': 4, 'source': 'Parcel Dash rematch cross-trial and passive cross-parent',
               'intervention': 'Retimed delivery and released strips; successful play recorded on-time. JPEGs unchanged.',
               'request': dict(describe(camera.observe('trial', 104)), reply=PRESS), 'results': outcomes}
    args.output.write_text(json.dumps(results, indent=2) + '\n')
