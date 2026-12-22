"""Stage an independent road-and-river game with its own original artwork and physics."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

from stage import copy_organizer

REVISION = '1e279d1c58bb0e2d1431913a76090f89820d962e'
ARCHIVE = '7a44beadad847ba26cc9f3c63fcf86fcdb99612ffdb2e517d3f32deeedc1a023'


def stage(sdk, archive, output):
    if not archive.exists():
        with urlopen(f'https://codeload.github.com/y2kiah/frogger/tar.gz/{REVISION}',timeout=40) as stream:
            blob = stream.read()
        if sha256(blob).hexdigest() != ARCHIVE:
            raise ValueError('Unexpected asset archive')
        archive.write_bytes(blob)
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('Unexpected asset archive')
    copy_organizer(sdk, output)
    game = output / 'assets' / 'crossing'
    game.mkdir(parents=True)
    with tarfile.open(archive) as src:
        for item in src:
            if item.isfile():
                parent, sep, leaf = item.name.partition('/')
                if parent != f'frogger-{REVISION}' or not sep or Path(leaf).name != leaf:
                    raise ValueError('Unexpected asset path')
                (game / leaf).write_bytes(src.extractfile(item).read())
    info = dict(entry='crossing/index.html', title='Practice game', genre='arcade', published=False,
                description='Guide five frogs across the road and river to the bridge. Avoid traffic and ride logs over the water.',
                controls='Use the arrow keys to move one space up, down, left or right.')
    (output / 'games.json').write_text(json.dumps(dict(default_minutes=.5, default_viewport=[920,760],
                                                     games={'crossing':info}), indent=2)+'\n')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('sdk','archive','output'):
        cli.add_argument(name,type=Path)
    stage(**vars(cli.parse_args()))
