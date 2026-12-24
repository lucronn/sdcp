"""Run the four frozen notebooks and keep the original cameras."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def run(root, project, parent, trial):
    pins = json.loads((HERE / 'pins.json').read_bytes())
    for role, path in [('parent', parent), ('trial', trial)]:
        assert sha256(path.read_bytes()).hexdigest() == pins[role]
    for name, day in [('standard', '2028-04-19'), ('wide', '2028-04-20')]:
        registry = root / ('kit-' + name) / 'games.json'
        assert sha256(registry.read_bytes()).hexdigest() == pins['registries'][name]
        for role, book in [('parent', parent), ('trial', trial)]:
            prefix = name + '-' + role
            with (root / (prefix + '.log')).open('x') as log:
                command = [sys.executable, HERE.parent / 'play.py', project, root / ('kit-' + name),
                           book, root / prefix, 'court_b', '--minutes', '1', '--day', day,
                           '--seed-salt', 'two-paddle-rally', '--profile-decisions']
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
            print(prefix, flush=True)


if __name__ == '__main__':
    run(*(Path(v).resolve() for v in sys.argv[1:]))
