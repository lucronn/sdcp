"""Rebuild the warehouse reader from the frozen contest source package."""
from argparse import ArgumentParser
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'racing-health/racing-side-clearance'))
from release_package import digest, pack_staged, read


def build(source,kit,output):
    parent=read(HERE/'parent.json')
    trial=read(HERE/'builds.json')['trial']
    assert digest(source)==parent['source']
    output.mkdir(parents=True)
    staged=output/'staged'
    with tarfile.open(source) as archive:
        archive.extractall(staged,filter='data')
    subprocess.run(['patch','-p1','-i',HERE/'reader.patch'],cwd=staged,check=True)
    for name,expected in trial['files'].items():
        assert digest(staged/name)==expected
    shutil.copyfile(HERE/'test_wall_scanlines.py',staged/'tests/test_wall_scanlines.py')
    return pack_staged(staged,kit,output,parent,trial)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('source','kit','output'):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    print(build(args.source.resolve(),args.kit.resolve(),args.output.resolve()))
