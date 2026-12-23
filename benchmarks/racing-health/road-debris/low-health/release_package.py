"""Produce a repeatable source package and rebuild the exact notebook from it."""
import argparse
import gzip
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from courses import HERE, HEALTH, read
from pair import save


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def package(source, kit, root):
    pins=read(HERE.parent/'release.json')
    trial=read(HERE/'builds.json')['trial']
    assert digest(source)==pins['source']
    root.mkdir()
    staged=root/'staged'
    with tarfile.open(source) as archive:
        archive.extractall(staged,filter='data')
    reserve=HEALTH/'return-reserve'
    for patch in (reserve/'planner.patch',reserve/'committed-return/other.patch',HERE/'low-health.patch'):
        subprocess.run(['patch','-p1','-i',patch],cwd=staged,check=True)
    assert digest(staged/'agent.py')==trial['agent']
    for test in (reserve/'test_return_budget.py',HERE.parent/'test_solid_marks.py',HERE/'test_low_health.py'):
        dest=staged/'tests'/test.name
        assert not dest.exists()
        shutil.copyfile(test,dest)
    archive=root/'practice-source.tar.gz'
    with archive.open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0) as compressed:
        with tarfile.open(fileobj=compressed,mode='w|',format=tarfile.GNU_FORMAT) as tar:
            for file in sorted(p for p in staged.rglob('*') if p.is_file()):
                info=tarfile.TarInfo(file.relative_to(staged).as_posix())
                info.size=file.stat().st_size
                info.mode=0o644
                with file.open('rb') as data:
                    tar.addfile(info,data)
    installed=root/'installed'
    with tarfile.open(archive) as packaged:
        packaged.extractall(installed,filter='data')
    book=root/'sdcp-contest.ipynb'
    subprocess.run([sys.executable,'build_submission.py',book],cwd=installed,check=True)
    assert digest(book)==trial['notebook']
    helpers,=[c for c in read(book)['cells'] if c['id']=='native-helpers']
    subprocess.run([sys.executable,'-c',''.join(helpers['source'])+'\nassert len(results)==6 and all(results.values())'],cwd=installed,check=True)
    result=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests'],cwd=installed,
            env={**os.environ,'PYTHONPATH':str(kit)},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (root/'installed-tests.txt').write_text(result.stdout)
    result.check_returncode()
    assert 'Ran 721 tests' in result.stdout and 'skipped' not in result.stdout and result.stdout.rstrip().endswith('OK')
    record=dict(parent=pins['source'],source=digest(archive),notebook=digest(book),agent=digest(installed/'agent.py'),
                installed_tests=721,native_helpers=sorted(p.name for p in installed.glob('*.so')))
    assert len(record['native_helpers'])==6
    save(root/'package.json',record)
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','kit','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    print(package(a.parent.resolve(),a.kit.resolve(),a.output.resolve()))
