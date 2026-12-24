"""Download the source recordings and verify both notebooks without starting a browser."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

import pyarrow as pa

from hosted import DRIVER, EARLIER, prepare
from install import install
from verify import study

HERE = Path(__file__).resolve().parent


def restore(root):
    root.mkdir()
    staged = root / 'release'
    prepare.stage(staged, notebook_release=DRIVER)
    source, kit = staged / 'source', staged / 'kit'
    install(source)
    earlier = staged / 'earlier.ipynb'
    url = 'https://github.com/lucronn/sdcp/releases/download/pictured-disc-endgames/sdcp-contest.ipynb'
    earlier.write_bytes(prepare.verified(prepare.fetch(url), EARLIER, earlier.name))
    archive = json.loads((HERE / 'archive.json').read_bytes())
    url = 'https://github.com/lucronn/sdcp/releases/download/' + archive['tag'] + '/' + archive['name']
    packed = root / archive['name']
    data = prepare.verified(prepare.fetch(url), archive['sha256'], archive['name'])
    if len(data) != archive['bytes']:
        raise ValueError('Public recording size differs')
    packed.write_bytes(data)
    del data
    receipts = root / 'original'
    with pa.input_stream(str(packed), compression='zstd') as stream, tarfile.open(fileobj=stream, mode='r|') as tar:
        tar.extractall(receipts, filter='data')
    for game in ('maze', 'board'):
        before = study(receipts, game == 'board', game == 'maze')
        if before != json.loads((HERE / f'mac-{game}.json').read_bytes()):
            raise ValueError('Original Mac clocks or controls differ')
        out = root / (game + '-replay')
        subprocess.run([sys.executable, source / 'practice_replay.py', receipts / 'portable' / game,
                        earlier, out, '--official', kit], check=True)
        original_log = receipts / ('compact-' + game + '-replay') / 'turns.jsonl'
        replayed = out / 'turns.jsonl'
        def rows(path):
            return [json.loads(row) for row in path.read_bytes().splitlines()]
        if rows(replayed) != rows(original_log):
            raise ValueError(f'{game} replay differs from the Mac notebook')
        if game == 'board':
            if sha256((out / 'difference.jpg').read_bytes()).digest() != sha256((receipts / 'board-replay/difference.jpg').read_bytes()).digest():
                raise ValueError('First differing camera does not match the live game')
        print(game, len(rows(replayed)), 'verified', flush=True)


if __name__ == '__main__':
    restore(Path(sys.argv[1]).resolve())
