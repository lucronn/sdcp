"""Join both new maze runs to the earlier-exit games and reread the pictured results."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from play import AGENT, GAMES, PARENT, TRIAL

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'qualification'))
from check import forks, maze_run, read_game


def game(month):
    date, target = GAMES[month]
    current, rows, files, job = maze_run(month, 'nearby', date, folder=HERE/'mac',
                                         identities={'nearby': TRIAL, 'nearby_agent': AGENT})
    archive = (HERE.parent/'qualification/mac/october-trial.tar.xz' if month == 'october'
               else HERE.parent/'mac-april.tar.xz')
    earlier, reference, _ = read_game(archive, PARENT, date)
    assert current['seed'] == earlier['seed']
    difference = forks(reference, rows)
    shared = difference['first_changed_reply_on_shared_picture']
    if shared:
        frame = shared['frame']
        shared['original_picture'] = sha256(files[f'fork-{frame}.jpg']).hexdigest()
        assert shared['original_picture'] == rows[frame]['image_sha256'] == reference[frame]['image_sha256']
    score = current['peak']['score']
    return dict(date=date, new=current, previous=earlier['peak'], target=target,
                difference_from_target=score-target, comparison=difference,
                passed=current['full_and_clean'] and score>=target), job


def verify():
    october, first = game('october')
    april, second = game('april')
    predecessor = json.loads((HERE.parent/'qualification/mac/october-predecessor.job.json').read_bytes())
    assert predecessor['end_ns'] <= first['start_ns'] <= first['end_ns'] <= second['start_ns']
    return dict(notebook=TRIAL, october=october, april=april, recovery_passed=october['passed'] and april['passed'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('month', nargs='?', choices=GAMES)
    args = parser.parse_args()
    print(json.dumps(game(args.month)[0] if args.month else verify(), indent=2))
