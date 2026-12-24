"""Build the contestant package from the pinned released archive and the measured change."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent


def package(source,kit,output):
    pins=json.loads((HERE/'practice.json').read_bytes())
    trial=json.loads((HERE/'builds.json').read_bytes())['trial']
    assert sha256(source.read_bytes()).hexdigest()==pins['source']
    output.mkdir()
    stage=output/'staged'
    with tarfile.open(source) as archive:
        archive.extractall(stage,filter='data')
    subprocess.run(['patch','-p1','-i',HERE/'reader.patch'],cwd=stage,check=True)
    shutil.copyfile(HERE/pins['test_file'],stage/'tests'/pins['test_file'])
    sys.path.insert(0,str(HERE.parents[1]/'racing-health/racing-side-clearance'))
    from release_package import pack_staged
    result=pack_staged(stage,kit,output,pins,trial)
    assert result['installed_tests']==pins['test_counts'][1]
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('source','kit','output'): cli.add_argument(name,type=Path)
    args=cli.parse_args()
    print(json.dumps(package(args.source.resolve(),args.kit.resolve(),args.output.resolve()),indent=2))
