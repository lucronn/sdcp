"""Apply the reporting changes to the published practice source."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tarfile


HERE = Path(__file__).resolve().parent
SOURCE_HASH = '7d02f0b5131919f8c74ceba58215928106114ba42fcf5aa082b50cb4ab964c8c'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    if sha256(args.archive.read_bytes()).hexdigest() != SOURCE_HASH:
        parser.error('The archive must match the paddle-command-clock practice source')
    args.destination.mkdir()
    with tarfile.open(args.archive) as bundle:
        bundle.extractall(args.destination, filter='data')
    subprocess.run(['patch', '-p1', '-i', str(HERE/'recorder.patch')], cwd=args.destination, check=True)
    shutil.copyfile(HERE/'practice_references.py', args.destination/'practice_references.py')
    shutil.copyfile(HERE/'test_practice_references.py', args.destination/'tests/test_practice_references.py')
