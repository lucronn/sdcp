"""Rebuild both entrants and independently audit the published Linux race records."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from scores import COURSES, FRESH, HEALTH, HERE, OLDER, PRIMARY, read
from courses import build
from release_package import package
from race_archives import unpack_archive
from assess import steering


def fetch(folder, name, row):
    archive = folder / (name + '.tar.zst')
    with urlopen(row['url'],timeout=120) as response, archive.open('wb') as out:
        shutil.copyfileobj(response,out)
    unpack_archive(row,archive,folder/name)


def paths(linux, previous_s, previous_t):
    return {'s':steering(previous_s,linux/'s/s-trial'), 't':steering(previous_t,linux/'t/t-trial')}


def audit_group(root, players, group):
    linux = root / group
    linux.mkdir()
    manifest = read(HERE / (group+'-archives.json'))
    groups = {'primary': PRIMARY, 'regression': OLDER + FRESH, 'repeat': ('u',)}
    names = groups[group]
    assert set(manifest) == set(names)

    def replay(name):
        fetch(linux, name, manifest[name])
        folder = linux / name
        for role in ('kit', 'release', 'trial'):
            (folder / role).symlink_to(players / role, target_is_directory=True)
        for role in ('release', 'trial'):
            original = read(folder / (role + '-audit.json'))
            subprocess.run([sys.executable, HERE / 'courses.py', folder, name, '--audit', role], check=True)
            assert read(folder / (role + '-audit.json')) == original
        print(name, 'both original races matched', flush=True)

    with ThreadPoolExecutor(max_workers=2) as workers:
        list(workers.map(replay, names))
    if group == 'repeat':
        subprocess.run([sys.executable, HERE / 'repeat_u.py', linux, '--check'], check=True)
    else:
        subprocess.run([sys.executable, HERE / 'scores.py', linux, group, '--check'], check=True)
    if group == 'primary':
        prior = root / 'prior'
        prior.mkdir()
        fetch(prior,'s',read(HERE.parent/'archives.json')['key376'])
        fetch(prior,'t',read(HEALTH/'return-reserve/committed-return/archives.json')['t'])
        assert paths(linux,prior/'s/s-player',prior/'t/t-other') == read(HERE/'native-matches.json')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--regression',action='store_true')
    a=p.parse_args()
    root=a.root.resolve()
    root.mkdir()
    players=root/'players'
    build(players)
    subprocess.run([sys.executable,HERE.parent/'check_install.py',players/'trial.ipynb',root/'installed',
                    players/'trial',players/'kit'],check=True)
    subprocess.run([sys.executable,'-c',
        'import sys,unittest;sys.path[:0]=sys.argv[1:3];'
        's=unittest.defaultTestLoader.discover(sys.argv[3],"test_low_health.py");'
        'assert s.countTestCases()==3;sys.exit(not unittest.TextTestRunner().run(s).wasSuccessful())',
        root/'installed',players/'kit',HERE],cwd=root/'installed',check=True)
    audit_group(root,players,'primary')
    if a.regression:
        audit_group(root,players,'regression')
        audit_group(root,players,'repeat')
        stock=root/'stock'
        stock.mkdir()
        for name,row in read(HERE/'stock-archives.json').items():
            fetch(stock,name,row)
        subprocess.run([sys.executable,HERE/'verify_stock.py',stock,players,'--check'],check=True)
        prior_release = read(HERE.parent / 'release.json')['release']
        base = 'https://github.com/lucronn/sdcp/releases/download/'
        parent = root / 'parent-source.tar.gz'
        with urlopen(base + prior_release + '/practice-source.tar.gz', timeout=120) as response, parent.open('wb') as output:
            shutil.copyfileobj(response, output)
        rebuilt = root / 'package'
        assert package(parent, players / 'kit', rebuilt) == read(HERE / 'package.json')
        source = rebuilt / 'practice-source.tar.gz'
        with urlopen(base + 'racing-low-health-debris/practice-source.tar.gz', timeout=120) as response:
            assert response.read() == source.read_bytes()
        subprocess.run([sys.executable, HERE / 'selection.py', source, '--check'], check=True)
