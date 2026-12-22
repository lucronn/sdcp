"""Stage the unmodified offline crossing game beside the pinned public organizer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REVISION = 'ec7b2c6995bb89dcf63a84de4bfe09c137807f1a'
ARCHIVE = 'b504e6102e72a1cdb27fbdc8d3152b773936b74ce9e2c367d58c2d3139121791'
CASES = {
    'a': ((720, 640), '2026-12-22', 'lanes-dec22',
          'Cross the road and river to reach the far bank. Dodge moving traffic and ride the floating logs across the water.',
          'Use the arrow keys to move one space at a time. Up is toward the far bank.'),
    'b': ((900, 720), '2027-02-25', 'lanes-feb25',
          'Get from the near bank to the opposite side. Avoid cars and use moving logs to cross the river.',
          'Move across the lanes with the arrow keys. Each press hops one space.'),
}
FILES = ('index.html', 'frog.js', 'sketch.js', 'row.js', 'rectangle.js', 'obstacle.js',
         'libraries/p5.js', 'libraries/p5.dom.js', 'libraries/p5.sound.js', 'LICENSE', 'README.md')


def copy_organizer(sdk, output):
    output.mkdir(parents=True, exist_ok=False)
    pins = json.loads((HERE.parent / 'submission-output/public-roster/hosted-linux/inputs.json').read_bytes())
    for name, digest in pins['files'].items():
        if name.startswith(('gga/', 'kaggle_evaluation/')):
            data = (sdk / name).read_bytes()
            if sha256(data).hexdigest() != digest:
                raise ValueError(f'Organizer file differs: {name}')
            target = output / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)


def stage(sdk, archive, output, case):
    if not archive.exists():
        url = f'https://codeload.github.com/CodingTrain/Frogger/tar.gz/{REVISION}'
        with urlopen(url, timeout=40) as response:
            data = response.read()
        if sha256(data).hexdigest() != ARCHIVE:
            raise ValueError('Unexpected upstream archive')
        archive.write_bytes(data)
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('Upstream archive digest does not match')
    copy_organizer(sdk, output)
    with tarfile.open(archive) as game:
        for name in FILES:
            path = output / 'assets' / 'crossing' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(game.extractfile(f'Frogger-{REVISION}/{name}').read())
    size, _, _, goal, controls = CASES[case]
    entry = dict(entry='crossing/index.html', title='Unfamiliar game', genre='arcade', published=False,
                 description=goal, controls=controls)
    (output / 'games.json').write_text(json.dumps(dict(default_minutes=0.5, default_viewport=size,
                                                      games={'crossing': entry}), indent=2) + '\n')


if __name__ == '__main__':
    args = ArgumentParser(description=__doc__)
    for name in ('sdk', 'archive', 'output'):
        args.add_argument(name, type=Path)
    args.add_argument('case', choices=CASES)
    stage(**vars(args.parse_args()))
