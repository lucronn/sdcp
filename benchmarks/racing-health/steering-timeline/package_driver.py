"""Build the trial practice package by replacing the measured files in the prior public source."""
from argparse import ArgumentParser
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from run import HERE, SOURCE, digest, read


def package(parent, output):
    if digest(parent)!=SOURCE:
        raise ValueError('Unexpected practice source')
    with TemporaryDirectory() as name:
        work=Path(name)
        with tarfile.open(parent) as tar:
            tar.extractall(work,filter='data')
        subprocess.run(['patch','-p1','-i',HERE/'return.patch'],cwd=work,check=True)
        (work/'tests/test_refill_return.py').write_bytes((HERE/'test_return.py').read_bytes())
        assert digest(work/'agent.py')==read(HERE/'builds.json')['trial']['agent']
        with output.open('wb') as raw,GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as compressed:
            with tarfile.open(fileobj=compressed,mode='w|',format=tarfile.GNU_FORMAT) as archive:
                for path in sorted(work.rglob('*')):
                    if path.is_file():
                        member=tarfile.TarInfo(path.relative_to(work).as_posix())
                        member.mode=0o644
                        member.size=path.stat().st_size
                        with path.open('rb') as src:
                            archive.addfile(member,src)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path)
    parser.add_argument('output',type=Path)
    a=parser.parse_args()
    package(a.base,a.output)
