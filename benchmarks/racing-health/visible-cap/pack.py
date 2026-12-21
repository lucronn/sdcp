"""Package the five real organizer runs and deduplicate identical delivered JPEGs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

NAMES = ('diagnostic-course', 'mac-installed', 'mac-candidate', 'linux-installed', 'linux-candidate')


def pack(work, dest, names):
    seen = set()
    with tarfile.open(dest, 'x:xz', preset=3) as output:
        for name in names:
            folder = work / name
            for file in ('practice.json', 'gga_run_details.json', 'turns.jsonl', 'packets.jsonl',
                         'submission.parquet', 'last-hud.jpg', 'last-hud.json'):
                output.add(folder / file, f'{name}/{file}', recursive=False)
            if (folder / 'race-peak.jpg').is_file():
                output.add(folder / 'race-peak.jpg', f'{name}/race-peak.jpg', recursive=False)
            for line in (folder / 'packets.jsonl').read_text().splitlines():
                row = json.loads(line)
                keys = [key for group in ('frames', 'history') for _, key in row.get(group, ())]
                for digest in [*keys, row['image']]:
                    if digest in seen:
                        continue
                    src = folder / 'pictures' / (digest + '.jpg')
                    assert sha256(src.read_bytes()).hexdigest() == digest
                    output.add(src, f'pictures/{digest}.jpg', recursive=False)
                    seen.add(digest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.archive.parent) as directory:
        staged = Path(directory) / 'races.tar.xz'
        pack(args.work, staged, NAMES)
        staged.replace(args.archive)
