"""Measure two archived practice games from the original controls, route files and JPEGs."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'passage-closures'))
from inspect_game import read, score
from distant_step import compare


def route(game, summary):
    raw = read(game.parent / (game.name + '-route.json'))
    if raw['notebook'] != summary['notebook'] or raw['matching_decisions'] != summary['decisions']:
        raise ValueError('Camera and native route refer to different notebooks or turns')
    return {k: raw[k] for k in ('matching_decisions', 'accepted_forward_intervals',
                                'distinct_estimated_positions', 'phases')}


def pair(old, new, reader):
    pins = read(HERE / 'builds.json')
    earlier, _, _ = score(old, reader)
    revised, _, _ = score(new, reader)
    if earlier['notebook'] != pins['release']['notebook'] or revised['notebook'] != pins['trial']['notebook']:
        raise ValueError('The game was played by a different notebook')
    return {'course':new.name, 'same_seed':earlier['seed']==revised['seed'],
            'same_opening':earlier['opening']==revised['opening'], 'baseline':earlier,'trial':revised,
            'comparison':compare(old,new), 'baseline_route':route(old,earlier), 'trial_route':route(new,revised)}


def digest(file):
    with file.open('rb') as data:
        return file_digest(data,'sha256').hexdigest()


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('previous', type=Path)
    cli.add_argument('trial', type=Path)
    cli.add_argument('--reader', type=Path, default=HERE.parent/'passage-closures/read_card_tesseract.py')
    a = cli.parse_args()
    print(json.dumps(pair(a.previous, a.trial, a.reader.resolve()),indent=2))
