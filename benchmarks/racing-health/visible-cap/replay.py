"""Compare both notebook race controllers on the exact same recorded organizer packets."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def load_agent(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def compare(folder, installed, candidate):
    first = installed.RaceScroll()
    second = candidate.RaceScroll()
    changed, readings = [], []
    measure = candidate.racing_car_under_orange
    frame = None

    def measured(colors, player):
        fitted = measure(colors, player)
        if player != fitted:
            readings.append({'frame': frame, 'original': player, 'corrected': fitted})
        return fitted

    candidate.racing_car_under_orange = measured
    pictures = folder / 'pictures'
    if not pictures.is_dir():
        pictures = folder.parent / 'pictures'

    def picture(digest):
        data = (pictures / (digest + '.jpg')).read_bytes()
        assert sha256(data).hexdigest() == digest
        return data

    n = 0
    try:
        with (folder / 'packets.jsonl').open() as packets, (folder / 'turns.jsonl').open() as turns:
            for packet_line, turn_line in zip(packets, turns, strict=True):
                packet, turn = json.loads(packet_line), json.loads(turn_line)
                if 'info' in packet:
                    info = packet.pop('info')
                frame = packet['frame']
                assert frame == turn['frame'] and packet['image'] == turn['image_sha256']
                packet['image'] = picture(packet['image'])
                packet['frames'] = [(sec, picture(digest)) for sec, digest in packet['frames']]
                obs = SimpleNamespace(info=info, **packet)
                base = installed.race_action(obs, first)
                trial = candidate.race_action(obs, second)
                assert (base.tool, base.params) == (turn['tool'], turn['params']), frame
                if (base.tool, base.params) != (trial.tool, trial.params):
                    changed.append({'frame': frame, 'jpeg': turn['image_sha256'],
                                    'installed': [base.tool, base.params], 'trial': [trial.tool, trial.params]})
                n += 1
    finally:
        candidate.racing_car_under_orange = measure
    return {'original_decisions_reproduced': n, 'changed_decisions': changed, 'corrected_readings': readings}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('installed_source', type=Path)
    parser.add_argument('candidate_source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.installed_source.parent.resolve()))
    report = compare(args.folder, load_agent(args.installed_source, 'installed_race'),
                     load_agent(args.candidate_source, 'candidate_race'))
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print('reproduced', report['original_decisions_reproduced'], 'corrected', len(report['corrected_readings']),
          'changed decisions', len(report['changed_decisions']), 'first change', report['changed_decisions'][:1])
