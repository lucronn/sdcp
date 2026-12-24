"""Time complete practice commands, including notebook installation and game loading."""
import json
from pathlib import Path
import subprocess
import sys
import time


def measure(root, name, source, kit, book, game, *, second=None):
    output = root / name
    command = [sys.executable, str(source / 'practice_notebook.py'), str(book), str(output),
               '--official', str(kit), '--games', game, '--hash-frames', '--reuse-tool-catalog']
    if game == 'blarglike':
        command += ['--minutes', '.5', '--practice-date', '2027-03-15',
                    '--practice-seed-salt', 'paired-camera-mar15']
    elif game == 'columns':
        command += ['--minutes', '.25', '--practice-date', '2026-12-24',
                    '--practice-seed-salt', 'columns-dec24', '--withhold-game-labels']
    else:
        raise ValueError(game)
    if second is not None:
        command += ['--compare-notebook', str(second)]
    with (root / (name + '.log')).open('x') as log:
        start = time.monotonic()
        result = subprocess.run(command, cwd=source, stdout=log, stderr=subprocess.STDOUT)
        elapsed = time.monotonic() - start
    (root / (name + '-clock.json')).write_text(json.dumps(dict(elapsed=elapsed, exit=result.returncode)) + '\n')
    result.check_returncode()
