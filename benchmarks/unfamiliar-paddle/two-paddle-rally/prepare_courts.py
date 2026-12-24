"""Create the two practice registries from the original court and public brief."""
import json
from pathlib import Path
import sys
from runpy import run_path

HERE = Path(__file__).resolve().parent
prepare = run_path(str(HERE.parent/'prepare.py'))['prepare']


def prepare_courts(official, assets, output):
    for name, size in (('standard', [800, 600]), ('wide', [960, 680])):
        kit = output / ('kit-' + name)
        prepare(official, kit, assets)
        registry = kit / 'games.json'
        settings = json.loads(registry.read_bytes())
        settings['default_viewport'] = size
        settings['games']['court_b'].update(
            description='Use both paddles to keep the ball in play. Return it at each end of the court.',
            controls='Use W and S to move the left paddle up and down. Use the up and down arrow keys to move the right paddle.'
        )
        registry.write_text(json.dumps(settings) + '\n')


if __name__ == '__main__':
    prepare_courts(*(Path(v).resolve() for v in sys.argv[1:]))
