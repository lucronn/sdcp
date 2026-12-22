"""Rescore the five original games and compare the traffic inside the two viewports."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
from PIL import Image
from referee import score

HERE = Path(__file__).resolve().parent
FIRST = 'a7dc20111a112e5fd85fa4da970aadac5a55be8df3603b7dc0daae57bfb43276'


def traffic_samples(run):
    packets = json.loads((run / 'pictures.json').read_bytes())
    rows = [125,175,225,325,375,425]
    for packet in packets:
        for t, key in packet['recent']:
            with Image.open(run / 'pictures' / (key+'.jpg')) as frame:
                rgb = np.asarray(frame.convert('RGB'))[rows, :500].astype(np.int16)
            player = (rgb[:,:,1] - rgb[:,:,0] > 70) & (rgb[:,:,1] - rgb[:,:,2] > 70)
            yield t, rgb[:,:,0] > 100, ~player


def original_games(root):
    builds = json.loads((HERE / 'builds.json').read_bytes())
    release, trial = (builds[k]['notebook'] for k in ('release','trial'))
    names = {'release-a':release,'crossing-1-a':FIRST,'frozen-a':trial,'release-b':release,'frozen-b':trial}
    scores = {name:score(root / name, digest) for name,digest in names.items()}
    for case in 'ab':
        older, newer = [scores[f'{role}-{case}'] for role in ('release','frozen')]
        assert older['seed'] == newer['seed'] and older['opening'] == newer['opening']
    changes = np.zeros(6,dtype=int)
    samples = np.zeros(6,dtype=int)
    frames = 0
    for a, b in zip(traffic_samples(root/'frozen-a'),traffic_samples(root/'frozen-b'),strict=True):
        t, first, seen = a
        assert t == b[0]
        valid = seen & b[2]
        changes += ((first != b[1]) & valid).sum(axis=1)
        samples += valid.sum(axis=1)
        frames += 1
    success = (all(s['clean'] for s in scores.values()) and
               all(scores['frozen-'+case]['crossings'] for case in 'ab') and
               sum(len(scores['frozen-'+case]['crossings']) for case in 'ab') >
               sum(len(scores['release-'+case]['crossings']) for case in 'ab'))
    return {'games':scores,'traffic_comparison':{'frames':frames,'observed_samples_by_lane':samples.tolist(),
            'different_samples_by_lane':changes.tolist()},'registered_mac_games_passed':success}


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('originals',type=Path)
    cli.add_argument('--check',type=Path)
    args = cli.parse_args()
    result = original_games(args.originals)
    if args.check and result != json.loads(args.check.read_bytes()):
        raise SystemExit('The scorecard differs from the original game records')
    print(json.dumps(result,indent=2))
