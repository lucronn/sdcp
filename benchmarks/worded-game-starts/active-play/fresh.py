"""Score both registered Breakout cameras with the existing five-frame contact referee."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from measure import BOOKS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'paddle-walls'))
from score import Court, score


def compare(folder):
    games = {}
    tallies = {}
    for role, digest in BOOKS.items():
        game = Court(folder / role, digest, 'fresh',
                     case=((1024, 768), '2026-12-15', 'round-start-picture-dec15'))
        games[role] = game
        tallies[role] = score(game)
    release, candidate = games.values()
    assert release.practice['seed'] == candidate.practice['seed']
    assert release.opening == candidate.opening
    inputs = lambda game: {r['frame']: (r['tool'], r['params']) for r in game.rows}
    original, trial = inputs(release), inputs(candidate)
    shared = sorted(original.keys() & trial.keys())
    frames = sorted(release.by_frame.keys() & candidate.by_frame.keys())
    return {'games': tallies, 'matching_seed': release.practice['seed'], 'same_opening': True,
            'shared_decisions': len(shared), 'identical_controls': sum(original[f] == trial[f] for f in shared),
            'shared_camera_frames': len(frames),
            'identical_camera_frames': sum(release.by_frame[f] == candidate.by_frame[f] for f in frames),
            'same_last_picture': release.packets[-1]['image'] == candidate.packets[-1]['image']}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    print(json.dumps(compare(parser.parse_args().folder), indent=2))
