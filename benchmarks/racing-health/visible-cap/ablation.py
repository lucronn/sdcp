"""Hold one part of the corrected car reading fixed during the recorded race."""
import argparse
import json
from pathlib import Path
import sys

from replay import compare, load_agent


def separate(folder, installed, trial):
    fitted_reading = trial.racing_car_under_orange
    result = {}
    for which in ('fill_only', 'center_only'):
        def fitted(colors, player):
            measured = fitted_reading(colors, player)
            if player is None:
                return None
            if which == 'fill_only':
                return (*player[:2], measured[2])
            return (*measured[:2], player[2])

        trial.racing_car_under_orange = fitted
        try:
            run = compare(folder, installed, trial)
        finally:
            trial.racing_car_under_orange = fitted_reading
        result[which] = {'installed_requests_checked': run['original_decisions_reproduced'],
                         'changed_requests': run['changed_decisions']}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('folder', 'installed', 'trial', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.installed.parent.resolve()))
    data = separate(args.folder, load_agent(args.installed, 'original_racer'), load_agent(args.trial, 'trial_racer'))
    args.output.write_text(json.dumps(data, indent=2) + '\n')
    print({name: [v['frame'] for v in row['changed_requests']] for name, row in data.items()})
