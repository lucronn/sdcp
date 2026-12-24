"""Play the public maze and compare the earlier notebook on the recorded trajectory."""
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic

from install import install

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'public-roster/hosted-linux'))
import prepare

DRIVER = dict(release='pictured-disc-opening',
              notebook='bca3881bd79c024cc4a918f67754b10908334b49602d8b506288474e31bdea80',
              source='9db56067a7d81d2a723806d71995bd443fe0c3f9979b1c80367754b2a9545776')
EARLIER = '47760a77a7a5558c3b9bd46a32ef85867b65c9c1715b84ace0f0d0ccce5f8cbd'


def timed(root, name, args):
    with (root / (name + '.log')).open('x') as log:
        start = monotonic()
        result = subprocess.run([sys.executable, *args], stdout=log, stderr=subprocess.STDOUT)
        clock = dict(seconds=monotonic() - start, exit=result.returncode)
    (root / (name + '-clock.json')).write_text(json.dumps(clock) + '\n')
    print(name, clock, flush=True)
    return result.returncode


def main(root, minutes):
    root.mkdir()
    staged = root / 'staged'
    prepare.stage(staged, notebook_release=DRIVER)
    book, source, kit = staged / 'sdcp-contest.ipynb', staged / 'source', staged / 'kit'
    earlier = staged / 'earlier.ipynb'
    url = 'https://github.com/lucronn/sdcp/releases/download/pictured-disc-endgames/sdcp-contest.ipynb'
    earlier.write_bytes(prepare.verified(prepare.fetch(url), EARLIER, earlier.name))
    install(source)
    game = root / 'maze-capture'
    options = ['--official', kit, '--games', 'blarglike', '--minutes', minutes, '--hash-frames',
               '--reuse-tool-catalog']
    if minutes == '.5':
        options += ['--practice-date', '2027-03-15', '--practice-seed-salt', 'paired-camera-mar15']
    if minutes == '.5' and timed(root, 'maze-live', [source / 'practice_notebook.py', book, root / 'maze-live', *options]):
        raise RuntimeError('Ordinary half-minute reference failed')
    code = timed(root, 'maze-capture', [source / 'practice_notebook.py', book, game, *options, '--record-requests'])
    receipt = json.loads((game / 'practice.json').read_bytes())
    if code and (receipt.get('wall_capped_s') is None or minutes != '10'):
        raise RuntimeError('Source game failed before producing a usable clock-limited recording')
    for i in (1, 2):
        name = f'maze-replay-{i}'
        if timed(root, name, [source / 'practice_replay.py', game, earlier, root / name, '--official', kit]):
            raise RuntimeError(name)
        result = json.loads((root / name / 'comparison.json').read_bytes())
        if result['status'] != 'matched_observations' or result['matched_prefix'] != receipt['steps']:
            raise RuntimeError(f'Replay stopped at {result}')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), sys.argv[2])
