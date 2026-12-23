"""Build both frozen contestants and run the registered camera comparisons."""
from argparse import ArgumentParser
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
sys.path.insert(0,str(BENCH/'submission-output/public-roster/hosted-linux'))
from prepare import fetch, stage_kit, verified

DOWNLOAD='https://github.com/lucronn/sdcp/releases/download/'
SOURCE='4f2ec34f1235a90a209c36093c6d716a64d8a014cc612b576e3c997eef2f1d03'
SEEDS={'a':314159,'c':161803,'d':141421,'stock':None}
ORDER=[('a','release'),('a','trial'),('c','trial'),('c','release'),
       ('d','release'),('d','trial'),('stock','trial'),('stock','release')]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def unpack(entry, directory):
    archive = directory.with_suffix('.tar.zst')
    archive.write_bytes(verified(fetch(entry['url']),entry['sha256'],archive.name))
    assert archive.stat().st_size == entry['bytes']
    with subprocess.Popen(['zstd','-dq','-c',archive],stdout=subprocess.PIPE) as decoder:
        with tarfile.open(fileobj=decoder.stdout,mode='r|') as tar:
            tar.extractall(directory,filter='data')
        while decoder.stdout.read(65536):
            pass
        if decoder.wait():
            raise ValueError('Incomplete race archive')


def prepare(root, *, source_url=DOWNLOAD+'distinct-racing-layouts/practice-source.tar.gz',
            source_sha=SOURCE, book_url=DOWNLOAD+'visible-gate-approach/sdcp-contest.ipynb',
            study_dir=HERE, patch_file='return.patch', test_file='test_return.py',
            test_name='test_refill_return.py', test_counts=(550,554), prerequisite_patches=()):
    root.mkdir(parents=True)
    kit=root/'kit'
    pins=read(BENCH/'submission-output/public-roster/hosted-linux/inputs.json')
    stage_kit(kit,pins)
    assert all(digest(kit/n)==h for n,h in pins['files'].items())
    package=root/'practice.tar.gz'
    package.write_bytes(verified(fetch(source_url),source_sha,'practice source'))
    ids=read(study_dir/'builds.json')
    for role in ('release','trial'):
        source=root/role
        with tarfile.open(package) as tar:
            tar.extractall(source,filter='data')
        if role=='trial':
            for patch in (*prerequisite_patches, patch_file):
                subprocess.run(['patch','-p1','-i',study_dir/patch],cwd=source,check=True)
            if test_file is not None:
                shutil.copyfile(study_dir/test_file,source/'tests'/test_name)
        book=root/(role+'.ipynb')
        subprocess.run([sys.executable,'build_submission.py',book],cwd=source,check=True)
        assert digest(book)==ids[role]['notebook'] and digest(source/'agent.py')==ids[role]['agent']
        cell,=[c for c in read(book)['cells'] if c['id']=='native-helpers']
        subprocess.run([sys.executable,'-c',''.join(cell['source'])+'\nassert all(results.values())'],cwd=source,check=True)
        with (root/(role+'-tests.log')).open('w') as log:
            subprocess.run([sys.executable,'-m','unittest','discover','-s','tests'],cwd=source,
                           env={**os.environ,'PYTHONPATH':str(kit)},stdout=log,stderr=subprocess.STDOUT,check=True)
        log=(root/(role+'-tests.log')).read_text()
        expected_tests = test_counts[0] if role == 'release' else test_counts[1]
        assert 'skipped' not in log and f'Ran {expected_tests} tests' in log and log.rstrip().endswith('OK')
    assert (root/'release.ipynb').read_bytes()==fetch(book_url)
    return pins


def game(root, road, role, *, minutes=.5, seed=None, profile_decisions=False):
    sys.path[:0]=[str(root/role),str(BENCH/'racing-health/visible-cap')]
    from race_packets import Recorder
    from practice_racing_course import racing_course
    import practice_notebook as practice

    out=root/(road+'-'+role)
    with racing_course(root/'kit','off_line',(SEEDS[road] if seed is None else seed)) as (kit,layout):
        os.environ.update(GGA_ROOT=str(kit),GGA_HEADLESS='1',GGA_GAMES='off_line',GGA_MINUTES=str(minutes))
        sys.path.insert(0,str(kit))
        from kaggle_evaluation import gga_gateway
        recording=Recorder()
        original=gga_gateway.GGAGateway._observation_request
        def observed(gateway,packet,tools):
            recording.observe(packet,tools)
            return original(gateway,packet,tools)
        gga_gateway.GGAGateway._observation_request=observed
        try:
            practice.practice(SimpleNamespace(games='off_line',minutes=minutes,notebook=root/(role+'.ipynb'),
                              output=out,practice_date=date(2026,7,23),hash_frames=True,
                              profile_decisions=profile_decisions),kit,racing_layout=layout)
        finally:
            gga_gateway.GGAGateway._observation_request=original
            if out.is_dir():
                (out/'pictures').mkdir()
                for key, raw in recording.pictures.items():
                    (out/'pictures'/(key+'.jpg')).write_bytes(raw)
                with (out/'packets.jsonl').open('w') as log:
                    for row in recording.rows:
                        log.write(json.dumps(row,separators=(',',':'))+'\n')


def capture(root):
    pins=prepare(root)
    schedule=[]
    for road,role in ORDER:
        start=time.monotonic_ns()
        with (root/(road+'-'+role+'.log')).open('x') as log:
            subprocess.run([sys.executable,__file__,root,'--game',road,role],stdout=log,stderr=subprocess.STDOUT,check=True)
        schedule.append(dict(road=road,role=role,start=start,end=time.monotonic_ns()))
        print('Finished',road,role,flush=True)
    assert all(digest(root/'kit'/n)==h for n,h in pins['files'].items())
    host=dict(system=platform.system(),arch=platform.machine(),kit=pins['commit'],files=len(pins['files']),
              source=SOURCE,builds=read(HERE/'builds.json'),github_run=os.environ.get('GITHUB_RUN_ID'),schedule=schedule)
    (root/'host.json').write_text(json.dumps(host,indent=2)+'\n')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('--game',nargs=2)
    opts=cli.parse_args()
    if opts.game:
        game(opts.root.resolve(),*opts.game)
    else:
        capture(opts.root.resolve())
