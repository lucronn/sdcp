"""Create a reproducible source archive from the released source and the frozen board patch."""
from argparse import ArgumentParser
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = 'd75557500d02b1054c3790f95fedfada2f1db4b0089cdec3ef5a42febb7e0505'


def package(base, output, *, study=HERE, expected_base=BASE, patch="player.patch", test_file="test_line_board.py"):
    identity = json.loads((study/'builds.json').read_bytes())['trial']['notebook']
    if sha256(base.read_bytes()).hexdigest() != expected_base:
        raise ValueError('The parent source archive differs from the tested release')
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        source = root/'source'
        with tarfile.open(base) as tar:
            names = {m.name for m in tar if m.isfile()}
            tar.extractall(source, filter='data')
        subprocess.run(['patch','-p1','-i',study/patch], cwd=source, check=True)
        test = 'tests/' + test_file
        (source/test).write_bytes((study/test_file).read_bytes())
        book = root/'sdcp-contest.ipynb'
        subprocess.run([sys.executable,source/'build_submission.py',book], check=True)
        if sha256(book.read_bytes()).hexdigest() != identity:
            raise ValueError('Packaged source does not rebuild the frozen notebook')
        members = names | {'line_board.py', test}
        with output.open('wb') as raw, GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as compressed:
            with tarfile.open(fileobj=compressed,mode='w|',format=tarfile.GNU_FORMAT) as archive:
                for name in sorted(members):
                    data=(source/name).read_bytes()
                    member=tarfile.TarInfo(name)
                    member.size,member.mode=len(data),0o644
                    archive.addfile(member,BytesIO(data))


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('base',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    cli.add_argument('--parent-sha256',default=BASE)
    cli.add_argument('--patch',default='player.patch')
    cli.add_argument('--test-file',default='test_line_board.py')
    args = cli.parse_args()
    package(args.base,args.output,study=args.study.resolve(),expected_base=args.parent_sha256,
            patch=args.patch,test_file=args.test_file)
