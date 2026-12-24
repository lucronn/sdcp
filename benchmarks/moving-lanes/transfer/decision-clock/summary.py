"""Collect the clock, original camera and organizer receipts for each registered pair."""
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def collect(root):
    outcomes = {}
    for name in ('july','may','november','ubuntu'):
        first = 'release' if name == 'ubuntu' else 'parent'
        earlier = read(root/f'{name}-{first}-score.json')
        later = read(root/f'{name}-trial-score.json')
        common = read(root/f'{name}-pair.json')
        assert all(earlier[k] == later[k] for k in ('salt','seed','date','expected_turns'))
        outcomes[name] = dict(release=earlier,trial=later,comparison=common)
    deltas = [len(pair['trial']['occupied_bays'])-len(pair['release']['occupied_bays'])
              for name,pair in outcomes.items() if name!='ubuntu']
    evidence=Path(__file__).resolve().parent
    return dict(pairs=outcomes,mac_frog_count_changes=deltas,
                mac_promotion_gate=any(n>0 for n in deltas) and all(n>=0 for n in deltas),
                linux_endings=read(evidence/'linux-endings.json'),linux_winning_route=read(evidence/'linux-winning-route.json'),
                linux_first_different_decision=read(root/'linux-clock-at-247s.json'),
                previous_recording_decision=read(root/'archived-clock-at-247s.json'))


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    args.output.write_text(json.dumps(collect(args.root),indent=2)+'\n')
