"""Build the downloadable practice source from the previous public package."""
from argparse import ArgumentParser
from hashlib import sha256
import gzip
from pathlib import Path
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = '4d001a9d77f82846725143f9bf8c1b31770c2301844363d2548fc1820d362e3c'
NOTEBOOK = '8ed23d645c56d5d8ae56ca5632f9a3b9757e6902892783a348195ff388ae6c7f'


def build(parent, output, *, sparse=False):
    if sha256(parent.read_bytes()).hexdigest() != BASE:
        raise ValueError('Unexpected parent practice package')
    with TemporaryDirectory() as folder:
        root = Path(folder)
        with tarfile.open(parent) as tar:
            tar.extractall(root, filter='data')
        subprocess.run(['patch', '-p1', '-i', HERE / 'practice.patch'], cwd=root, check=True)
        if sparse:
            subprocess.run(['patch', '-p1', '-i', HERE / 'sparse-opening.patch'], cwd=root, check=True)
        shutil.copyfile(HERE/'practice_racing_course.py', root/'practice_racing_course.py')
        shutil.copyfile(HERE/'test_practice_racing_course.py', root/'tests/test_practice_racing_course.py')
        with output.open('wb') as out, gzip.GzipFile(filename='', fileobj=out, mode='wb', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|',format=tarfile.GNU_FORMAT) as tar:
                for path in sorted(root.rglob('*')):
                    if path.is_file():
                        name = path.relative_to(root).as_posix()
                        member = tarfile.TarInfo(name)
                        member.mode = 0o644
                        member.size = path.stat().st_size
                        with path.open('rb') as src:
                            tar.addfile(member, src)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('parent', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--sparse',action='store_true',help='include the released sparse opening reader')
    args = p.parse_args()
    build(args.parent, args.output, sparse=args.sparse)
