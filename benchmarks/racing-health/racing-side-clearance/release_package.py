"""Produce a repeatable source package and rebuild the exact notebook from it."""
import argparse
import gzip
from hashlib import sha256
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from courses import HERE
from pair import read
from pair import save


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def package(source, kit, root, *, study=HERE, patch_name='planner.patch', test_pattern='test_race_*.py'):
    pins=read(study/'release.json')
    trial=read(study/'builds.json')['trial']
    assert digest(source)==pins['source']
    root.mkdir()
    staged=root/'staged'
    with tarfile.open(source) as archive:
        archive.extractall(staged,filter='data')
    subprocess.run(['patch','-p1','-i',study/patch_name],cwd=staged,check=True)
    assert digest(staged/'agent.py')==trial['agent']
    test, = sorted(study.glob(test_pattern))
    dest=staged/'tests'/test.name
    assert not dest.exists()
    shutil.copyfile(test,dest)
    return pack_staged(staged, kit, root, pins, trial)


def pack_staged(staged, kit, root, pins, trial):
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
    expected_helpers={'jpeg_rows_v1.so','change_grid_v1.so','mask_windows_v1.so',
                      'clear_search_v1.so','merge_board_v1.so','race_resize_v1.so'}
    expected_helpers.update(trial.get('additional_native_helpers', []))
    verify=f'\nassert set(results)=={expected_helpers!r} and all(results.values())'
    subprocess.run([sys.executable,'-c',''.join(helpers['source'])+verify],cwd=installed,check=True)
    result=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests'],cwd=installed,
            env={**os.environ,'PYTHONPATH':str(kit)},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (root/'installed-tests.txt').write_text(result.stdout)
    result.check_returncode()
    count = re.search(r'^Ran (\d+) tests? in ', result.stdout, re.MULTILINE)
    assert count and 'skipped' not in result.stdout and result.stdout.rstrip().endswith('OK')
    record=dict(parent=pins['source'],source=digest(archive),notebook=digest(book),agent=digest(installed/'agent.py'),
                installed_tests=int(count[1]),native_helpers=sorted(p.name for p in installed.glob('*.so')))
    assert set(record['native_helpers'])==expected_helpers
    save(root/'package.json',record)
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','kit','output'):
        p.add_argument(name,type=Path)
    p.add_argument('--study',type=Path,default=HERE)
    p.add_argument('--patch',default='planner.patch')
    p.add_argument('--tests',default='test_race_*.py')
    a=p.parse_args()
    print(package(a.parent.resolve(),a.kit.resolve(),a.output.resolve(),
                  study=a.study.resolve(),patch_name=a.patch,test_pattern=a.tests))
